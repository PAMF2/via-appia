/* Static traffic assignment by path-based gradient projection.
 *
 * Link cost is a + k * v^p. Pass k * (p + 1) in place of k to get the system optimum.
 * Every origin-destination pair keeps the list of paths it uses. Each round finds the
 * shortest paths at the current costs, adds the new ones, and then moves trips from dear
 * paths to the cheapest one with a Newton step. Stops when the relative gap,
 * 1 - (cost if everyone were on a shortest path) / (actual cost), is below `tol`.
 */
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef struct { int n; int *link; double flow; } Path;
typedef struct { int n, cap; Path *p; } Set;
typedef struct Block { struct Block *next; } Block;

typedef struct {
    int nodes, links, first_thru, pairs;
    int *from, *to, *start, *out;         /* links leaving node i: out[start[i]..start[i+1]) */
    int *orig, *dest;                     /* pairs sorted by origin */
    double *a, *k, *p, *trips;
    char *closed;
    double *v, *t, *dt, *dist, *best;     /* best[pair] = shortest cost */
    int *pred, *heap, *where, heap_n;
    Set *set, *saved;                     /* saved = starting point for closures */
    Block *blocks, *saved_blocks;         /* memory for paths */
    char *mark, *busy;
} Net;

static void *grab(size_t n) { void *p = calloc(n ? n : 1, 1); if (!p) abort(); return p; }
static void *copy(const void *s, size_t n) { void *p = grab(n); memcpy(p, s, n); return p; }

static double power(double v, double p) {
    if (v <= 0) return p == 0;
    if (p == 4) return v * v * v * v;
    if (p == 3) return v * v * v;
    return pow(v, p);
}

static void price(Net *g, int l) {
    double v = g->v[l] > 0 ? g->v[l] : 0;
    if (g->k[l] == 0) { g->t[l] = g->a[l]; g->dt[l] = 0; return; }
    double w = power(v, g->p[l] - 1);
    g->t[l] = g->a[l] + g->k[l] * w * v;
    g->dt[l] = g->k[l] * g->p[l] * w;
}

Net *net_new(int nodes, int links, int first_thru, const int *from, const int *to,
             const double *a, const double *k, const double *p,
             int pairs, const int *orig, const int *dest, const double *trips) {
    Net *g = grab(sizeof *g);
    size_t L = links * sizeof(double), N = (nodes + 1) * sizeof(int);
    g->nodes = nodes; g->links = links; g->first_thru = first_thru; g->pairs = pairs;
    g->from = copy(from, links * sizeof(int)); g->to = copy(to, links * sizeof(int));
    g->a = copy(a, L); g->k = copy(k, L); g->p = copy(p, L);
    g->orig = copy(orig, pairs * sizeof(int)); g->dest = copy(dest, pairs * sizeof(int));
    g->trips = copy(trips, pairs * sizeof(double));
    g->closed = grab(links); g->mark = grab(links); g->busy = grab(pairs);
    g->v = grab(L); g->t = grab(L); g->dt = grab(L);
    g->dist = grab(nodes * sizeof(double)); g->best = grab(pairs * sizeof(double));
    g->pred = grab(N); g->heap = grab(N); g->where = grab(N); g->start = grab(N + sizeof(int));
    g->out = grab(links * sizeof(int));
    for (int l = 0; l < links; l++) g->start[from[l] + 1]++;
    for (int i = 0; i < nodes; i++) g->start[i + 1] += g->start[i];
    int *fill = copy(g->start, N);
    for (int l = 0; l < links; l++) g->out[fill[from[l]]++] = l;
    free(fill);
    g->set = grab(pairs * sizeof(Set));
    return g;
}

static void drop_blocks(Block **list) { while (*list) { Block *b = *list; *list = b->next; free(b); } }
static void drop_sets(Net *g, Set **s) {
    if (*s) for (int i = 0; i < g->pairs; i++) free((*s)[i].p);
    free(*s); *s = NULL;
}

void net_free(Net *g) {
    drop_sets(g, &g->set); drop_sets(g, &g->saved);
    drop_blocks(&g->blocks); drop_blocks(&g->saved_blocks);
    void *all[] = {g->from, g->to, g->start, g->out, g->orig, g->dest, g->a, g->k, g->p, g->trips, g->closed,
                   g->mark, g->busy, g->v, g->t, g->dt, g->dist, g->best, g->pred, g->heap, g->where, g};
    for (size_t i = 0; i < sizeof all / sizeof *all; i++) free(all[i]);
}

static void sift_up(Net *g, int i) {
    int x = g->heap[i];
    while (i > 0) {
        int up = (i - 1) / 2;
        if (g->dist[g->heap[up]] <= g->dist[x]) break;
        g->heap[i] = g->heap[up]; g->where[g->heap[i]] = i; i = up;
    }
    g->heap[i] = x; g->where[x] = i;
}

static int pop(Net *g) {
    int top = g->heap[0], x = g->heap[--g->heap_n], i = 0;
    for (;;) {
        int c = 2 * i + 1;
        if (c >= g->heap_n) break;
        if (c + 1 < g->heap_n && g->dist[g->heap[c + 1]] < g->dist[g->heap[c]]) c++;
        if (g->dist[g->heap[c]] >= g->dist[x]) break;
        g->heap[i] = g->heap[c]; g->where[g->heap[i]] = i; i = c;
    }
    if (g->heap_n) { g->heap[i] = x; g->where[x] = i; }
    return top;
}

static void shortest(Net *g, int from) {
    for (int i = 0; i < g->nodes; i++) { g->dist[i] = HUGE_VAL; g->pred[i] = g->where[i] = -1; }
    g->dist[from] = 0; g->heap[0] = from; g->where[from] = 0; g->heap_n = 1;
    while (g->heap_n) {
        int i = pop(g);
        if (i < g->first_thru && i != from) continue;     /* no traffic through a zone */
        for (int e = g->start[i]; e < g->start[i + 1]; e++) {
            int l = g->out[e], j = g->to[l];
            double d = g->dist[i] + g->t[l];
            if (g->closed[l] || d >= g->dist[j]) continue;
            g->dist[j] = d; g->pred[j] = l;
            if (g->where[j] < 0) { g->where[j] = g->heap_n; g->heap[g->heap_n++] = j; }
            sift_up(g, g->where[j]);
        }
    }
}

static double path_cost(Net *g, const Path *q) {
    double c = 0;
    for (int i = 0; i < q->n; i++) c += g->t[q->link[i]];
    return c;
}

/* Append the path held in g->pred, unless the pair already has it. Returns its position. */
static int add_path(Net *g, int pair) {
    Set *s = &g->set[pair];
    int n = 0, o = g->orig[pair];
    for (int j = g->dest[pair]; j != o; j = g->from[g->pred[j]]) n++;
    for (int q = 0; q < s->n; q++) {
        if (s->p[q].n != n) continue;
        int i = n, j = g->dest[pair];
        while (i > 0 && s->p[q].link[i - 1] == g->pred[j]) { j = g->from[g->pred[j]]; i--; }
        if (i == 0) return q;
    }
    if (s->n == s->cap) {
        s->cap = s->cap ? 2 * s->cap : 2;
        s->p = realloc(s->p, s->cap * sizeof(Path));
        if (!s->p) abort();
    }
    Block *b = grab(sizeof *b + n * sizeof(int));
    b->next = g->blocks; g->blocks = b;
    Path q = {n, (int *)(b + 1), 0};
    for (int i = n - 1, j = g->dest[pair]; i >= 0; i--) { q.link[i] = g->pred[j]; j = g->from[g->pred[j]]; }
    s->p[s->n] = q;
    return s->n++;
}

/* Cost of path q minus cost of path b if x more trips had moved from q to b. */
static double difference(Net *g, const Path *q, const Path *b, double x) {
    double c = 0;
    for (int s = 0; s < 2; s++) {
        const Path *r = s ? b : q;
        for (int i = 0; i < r->n; i++) {
            int l = r->link[i];
            if (g->mark[l] != 1 + s) continue;
            double v = g->v[l] + (s ? x : -x), t = g->a[l] + (g->k[l] ? g->k[l] * power(v, g->p[l]) : 0);
            c += s ? -t : t;
        }
    }
    return c;
}

/* Even out the paths of one pair. Returns the time its trips were wasting before the move. */
static double balance(Net *g, Set *s) {
    int b = 0;
    double low = HUGE_VAL, waste = 0, trips = 0;
    for (int q = 0; q < s->n; q++) {
        double c = path_cost(g, &s->p[q]);
        waste += c * s->p[q].flow; trips += s->p[q].flow;
        if (c < low) { low = c; b = q; }
    }
    waste -= low * trips;
    if (waste <= 0) return 0;
    for (int q = 0; q < s->n; q++) {
        if (q == b || s->p[q].flow <= 0) continue;
        Path *x = &s->p[q], *y = &s->p[b];
        for (int i = 0; i < x->n; i++) g->mark[x->link[i]] = 1;
        for (int i = 0; i < y->n; i++) g->mark[y->link[i]] = g->mark[y->link[i]] == 1 ? 3 : 2;
        double gap = 0, slope = 0;
        for (int i = 0; i < x->n; i++) if (g->mark[x->link[i]] == 1) { gap += g->t[x->link[i]]; slope += g->dt[x->link[i]]; }
        for (int i = 0; i < y->n; i++) if (g->mark[y->link[i]] == 2) { gap -= g->t[y->link[i]]; slope += g->dt[y->link[i]]; }
        double move = gap <= 0 ? 0 : (slope > 0 && gap < slope * x->flow) ? gap / slope : x->flow;
        if (move > 0) {
            double after = difference(g, x, y, move);
            if (after < -0.5 * gap) {                      /* overshot: bisect instead */
                double lo = 0, hi = move;
                for (int i = 0; i < 40; i++) {
                    double mid = (lo + hi) / 2;
                    if (difference(g, x, y, mid) > 0) lo = mid; else hi = mid;
                }
                move = (lo + hi) / 2;
            }
            x->flow -= move; y->flow += move;
        }
        for (int i = 0; i < x->n; i++) { int l = x->link[i]; if (move > 0 && g->mark[l] == 1) { g->v[l] -= move; price(g, l); } }
        for (int i = 0; i < y->n; i++) { int l = y->link[i]; if (move > 0 && g->mark[l] == 2) { g->v[l] += move; price(g, l); } }
        for (int i = 0; i < x->n; i++) g->mark[x->link[i]] = 0;
        for (int i = 0; i < y->n; i++) g->mark[y->link[i]] = 0;
    }
    return waste;
}

static void reload(Net *g) {                               /* link flows from path flows */
    memset(g->v, 0, g->links * sizeof(double));
    for (int i = 0; i < g->pairs; i++)
        for (int q = 0; q < g->set[i].n; q++)
            for (int e = 0; e < g->set[i].p[q].n; e++) g->v[g->set[i].p[q].link[e]] += g->set[i].p[q].flow;
    for (int l = 0; l < g->links; l++) price(g, l);
}

/* Solve from the paths in g->set. Returns the relative gap, or -1 if a trip has no route. */
double net_solve(Net *g, double tol, int rounds, double *flow, double *cost) {
    double gap = 1;
    for (int r = 0; r <= rounds; r++) {
        reload(g);
        double all = 0, least = 0;
        for (int l = 0; l < g->links; l++) all += g->v[l] * g->t[l];
        int empty = 0;
        for (int i = 0; i < g->pairs; i++) {
            if (i == 0 || g->orig[i] != g->orig[i - 1]) shortest(g, g->orig[i]);
            double d = g->dist[g->dest[i]];
            if (d == HUGE_VAL) return -1;
            g->best[i] = d; least += d * g->trips[i];
            int at = add_path(g, i);
            double have = 0;
            for (int q = 0; q < g->set[i].n; q++) have += g->set[i].p[q].flow;
            if (have < g->trips[i] * (1 - 1e-12)) empty = 1;   /* some trips have no path yet */
            g->set[i].p[at].flow += g->trips[i] - have;    /* new trips, trips displaced by a closure, rounding */
        }
        gap = empty ? 1 : 1 - least / all;
        if (gap < tol || r == rounds) break;
        if (empty) reload(g);
        double small = 0.1 * tol * all / g->pairs;         /* skip pairs that are already even */
        for (int i = 0; i < g->pairs; i++) g->busy[i] = g->set[i].n > 1;
        for (int sweep = 0, left = 1; sweep < 20 && left; sweep++) {
            left = 0;
            for (int i = 0; i < g->pairs; i++) if (g->busy[i]) left += g->busy[i] = balance(g, &g->set[i]) > small;
        }
        for (int i = 0; i < g->pairs; i++) {               /* forget unused paths */
            Set *s = &g->set[i];
            int n = 0;
            for (int q = 0; q < s->n; q++) if (s->p[q].flow > 0) s->p[n++] = s->p[q];
            s->n = n;
        }
    }
    memcpy(flow, g->v, g->links * sizeof(double));
    memcpy(cost, g->best, g->pairs * sizeof(double));
    return gap;
}

/* Change the cost of the links and the number of trips. Paths in use keep their shares. */
void net_set(Net *g, const double *k, const double *trips) {
    for (int i = 0; i < g->pairs; i++)
        for (int q = 0; q < g->set[i].n; q++) g->set[i].p[q].flow *= trips[i] / g->trips[i];
    memcpy(g->k, k, g->links * sizeof(double)); memcpy(g->trips, trips, g->pairs * sizeof(double));
}

/* Keep the current solution as the starting point for closures. */
void net_save(Net *g) {
    Set *s = copy(g->set, g->pairs * sizeof(Set));
    for (int i = 0; i < g->pairs; i++) s[i].p = copy(s[i].p, s[i].cap * sizeof(Path));
    drop_sets(g, &g->saved); g->saved = s;
    Block **end = &g->blocks;
    while (*end) end = &(*end)->next;
    *end = g->saved_blocks; g->saved_blocks = g->blocks; g->blocks = NULL;
}

/* Close n links and put every trip back on the saved paths that remain. `cold` starts from no paths at all. */
void net_close(Net *g, int n, const int *closed, int cold) {
    memset(g->closed, 0, g->links);
    for (int i = 0; i < n; i++) g->closed[closed[i]] = 1;
    drop_blocks(&g->blocks);
    for (int i = 0; i < g->pairs; i++) {
        Set *s = &g->set[i], *b = &g->saved[i];
        if (s->cap < b->n) { s->cap = b->n; s->p = realloc(s->p, s->cap * sizeof(Path)); if (!s->p) abort(); }
        s->n = 0;
        if (cold) continue;
        for (int q = 0; q < b->n; q++) {
            int ok = 1;
            for (int e = 0; e < b->p[q].n && ok; e++) ok = !g->closed[b->p[q].link[e]];
            if (ok) s->p[s->n++] = b->p[q];
        }
    }
}
