# Protocol, written before any closure was solved

Written on 30 December 2026. At this point the network files had been downloaded and their headers read. No equilibrium had been computed.

## Question

The project asks whether traffic jams can be cut without building a road. This study goes one step further. Can *closing* a road cut total travel time for the same trips? Braess showed in 1968 that it can happen. How often does it happen on networks of real cities, how large is the gain, and who loses?

## Data

The networks, trip tables and best-known equilibrium flows in [TransportationNetworks](https://github.com/bstabler/TransportationNetworks). Sioux Falls (a small textbook network, not realistic), Anaheim, Winnipeg and Barcelona. Every link is tested in these four. Chicago Sketch is added on a random sample of 300 links if time allows (seed 20261230).

## Method

1. Solve user equilibrium: no driver can save time by changing route. Demand is fixed.
2. Validate against the published link flows and the published objective value, before any closure.
3. Close one directed link at a time, solve again, and compare total travel time.
4. A link is *closable* if it is a road between two junctions. Links that join a zone to the network are not roads and are left out, except in Sioux Falls, where zones are junctions. A closure that leaves any trip without a route is counted and left out.
5. Solve the system optimum: the routing that a perfect coordinator would choose. Its saving is the most that any rerouting could reach.

## Definitions fixed now

- **Helps:** total travel time falls by more than 0.0001% of the total and by more than 10 times the solver error.
- **Material:** falls by at least 0.1%. **Large:** falls by at least 1%.
- **Solver error:** the largest relative difference in total travel time between our solution and the published flows, and between solutions of the same case from two different starting points.
- **A trip loses** if its travel time rises by more than 0.1%.
- **Robust:** the closure helps at 0.8, 0.9, 1.0, 1.1 and 1.2 times the demand, and in at least 18 of 20 draws in which every link's capacity is wrong by a random factor (log-normal, 10%).

## Controls

- **Positive control.** The textbook Braess network. Closing the middle link must cut the time of each driver from 92 to 83.
- **Placebo 1.** Under coordinated routing a closure can never help. Any gain found there is solver error.
- **Placebo 2.** Closing a link that carries no traffic at equilibrium must change nothing.

## Robustness checks

Demand from 0.8 to 1.2. Random capacity errors. Closing both directions of a street instead of one.

## What each result would mean

- **Closing roads is a serious tool** if, in at least two of the three city networks, some robust closure gives a large gain.
- **It is close to a null** if fewer than 10% of closable links help and the best gain in every city network is below 1%.
- **Anything else is mixed** and will be reported as mixed.
