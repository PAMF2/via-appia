# Can closing a road make traffic faster?

Via Appia asks whether traffic jams can be cut without building a road. This study asks whether *closing* one can do it.

It sounds absurd, but it can happen. In a [textbook network from 1968](https://supernet.isenberg.umass.edu/facts/braess.html), a new shortcut raises the cost of every trip from 83 to 92. Each driver takes the shortcut because it is faster for them, and together they clog the roads around it. This is Braess's paradox. A [2008 study](https://arxiv.org/abs/0712.1598) found such streets in models of Boston, London and New York.

We closed 5,413 stretches of road, one at a time, in models of four real cities and one textbook town. Then we counted the travel time of every trip.

**It almost never helps, and when it does the gain is tiny.** This is close to a null result.

![Bars for five networks. Perfect coordination would save 1.75% to 3.86% of total travel time. The best single closure saves 0.21% in Anaheim, 0.11% in Barcelona, 0.04% in Winnipeg and 0.02% in the Chicago sample. No closure helps in Sioux Falls.](closing-roads.svg)

## What we found

| Network | Closures solved | Closures that help | Best closure saves | Perfect coordination would save |
| --- | --- | --- | --- | --- |
| Anaheim | 759 | 45 (5.9%) | 0.21% | 1.75% |
| Winnipeg | 2,263 | 56 (2.5%) | 0.04% | 3.86% |
| Barcelona | 1,945 | 66 (3.4%) | 0.11% | 2.29% |
| Chicago Sketch, random sample | 295 | 4 (1.4%) | 0.02% | 2.20% |
| Sioux Falls, textbook town | 76 | 0 | none | 3.82% |

Another 75 closures would leave some trip with no route, so they are left out. The Chicago figure comes from 300 random links out of 2,176. The 95% interval for its share is 0.5% to 3.4%. The other networks are complete counts.

- **No closure saved 1% of travel time.** Four saved 0.1% or more, three of them in Anaheim. The best one there is worth about 1.7 seconds per trip on an average trip of 13.6 minutes.
- **Most closures hurt.** Total time rises in 73% to 85% of closures in the three fully tested cities. Most of the rest close a road that carries no traffic in the model. The worst single closure adds 22% in Anaheim, 10% in Winnipeg and almost 100% in Barcelona.
- **Coordination is worth much more.** If a perfect planner chose every route, the same trips would take 1.75% to 3.86% less time. The best closure reaches 12% of that saving in Anaheim, 5% in Barcelona and 1% in Winnipeg.
- **Links overstate the number of roads.** Closing any piece of a road without junctions has the same effect. The 167 links that help in the three fully tested cities have 138 different effects.

## Who loses

A closure that lowers the total still makes some trips longer. We counted a trip as losing when its time rose by more than 0.1%.

| Best closure in | Trips that lose | Trips that gain | Worst trip |
| --- | --- | --- | --- |
| Anaheim | 8.0% | 21.9% | 56% longer |
| Winnipeg | 12.9% | 23.7% | 9% longer |
| Barcelona | 20.8% | 11.9% | 12% longer |

In Barcelona more trips lose than gain under the best closure. Across the 167 closures that help in these three cities, nobody loses in 19. None of those 19 saves more than 0.02%.

## Does it survive a different day?

Mostly not. A closure is permanent, but traffic changes.

| Of the closures that help at normal demand | Anaheim | Winnipeg | Barcelona |
| --- | --- | --- | --- |
| Total | 45 | 56 | 66 |
| Still help with 20% fewer trips | 18 | 10 | 12 |
| Still help with 10% fewer trips | 24 | 13 | 38 |
| Still help with 10% more trips | 31 | 26 | 17 |
| Still help with 20% more trips | 24 | 23 | 12 |
| Help at all five levels | 5 | 3 | 1 |

We also made every road's capacity wrong by a random 10%, twenty times. In Anaheim 10 of the best 25 closures still helped in at least 18 of the 20 draws. In Winnipeg it was 4 of 25 and in Barcelona 1 of 25. The best closure in Barcelona made traffic worse in six of the 20.

Only five closures passed both tests: three in Anaheim, one in Barcelona and one in the Chicago sample. They save between 0.02% and 0.08%.

## Other checks

- **Closing both directions of a street** does not change the picture. It helps in 12 of 216 streets in Anaheim, 16 of 957 in Winnipeg, 6 of 446 in Barcelona and none of 38 in Sioux Falls. The best saves 0.05%.
- **Closing many roads together** gives more, and is more fragile. We went down the list of helpful closures once, best first, and kept each one that still helped. In Anaheim 18 closures save 0.59%. With 20% fewer trips the same 18 closures *add* 0.60%. In Barcelona 17 closures save 0.39% and in Winnipeg 19 save 0.11%. Both sets add time with 20% fewer trips. We added this check after seeing the first results.
- **A sloppy solver invents paradoxes.** These solvers improve the answer step by step, and it is tempting to stop soon. We stopped ours at a relative gap of 0.001, a common measure of how far drivers are from their fastest route. Then 144 of 300 random closures in Winnipeg seemed to cut travel time by some amount. Only 12 truly do. At a gap of 0.0001 it was 38, and 7 of them were right. The same happens in Barcelona and less in Anaheim. Anyone who repeats this should solve far more tightly. We added this check after seeing the first results.

## Why you can trust the arithmetic

- **It reproduces the published answers.** Our total travel time matches the best-known solution of all five networks to at least 11 digits, before any closure.
- **It reproduces the textbook case.** Closing the shortcut cuts each driver's trip from 92 to 83.
- **Placebo 1.** With perfect coordination, closing a road can never help. None of 1,430 closures did: every one in Sioux Falls and Anaheim, and 300 random links each in Winnipeg and Barcelona.
- **Placebo 2.** Closing a road that nobody uses must change nothing. In 25 unused roads in each city, solved from an empty network, total time changed by at most 0.000002%.
- **A second check.** A separate shortest-route search in Python confirmed each city's best five closures: flows balance at every junction, and drivers could save at most one part in a billion of their total time by switching.
- **Solver error.** We solved each network's best closures and 25 random ones again from an empty network. The largest difference was 0.00003% of total travel time, in Anaheim. A closure counts as helping only when it saves more than 0.0001% and more than ten times the solver error of that network.

We wrote [the protocol](PROTOCOL.md) before solving any case. It says the result is close to a null if fewer than 10% of closures help and the best gain in every city is below 1%. Both held.

Four things differ from the protocol or go beyond it:

- The protocol did not say how to count closures at other levels of demand. We tested every closure that helped, plus all links in Sioux Falls and Anaheim and 300 random ones in Winnipeg and Barcelona. The share that helps in those random samples is 2% to 5%, except in Winnipeg with 10% more trips. There 30 of 297 help, or 10.1%, and the best saves 0.06%.
- Placebo 1 uses random samples in the two larger networks, and placebo 2 uses 25 links in each city.
- We tested wrong capacities on the best 25 closures of each city and on every one that helped at all levels of demand.
- Closing many roads together and stopping the solver early were added later.

## What this model cannot show

- **It has no queues.** The model is static. Every trip in the hour is spread evenly and a jam never grows back into the junction behind it. A closure could do better or worse on a real street. This is the largest limit.
- **It has no traffic lights or turns.** Closing a side road can free green time at a junction. The model cannot see that gain.
- **The same trips are made whatever happens.** People also change their hour, their transport or their destination. A [review of real cases](https://www.fhwa.dot.gov/planning/css/resources/distraffic) found that traffic can fall when road space is taken away. That is a different effect and it could be larger than this one.
- **Everybody knows every travel time** and picks the fastest route. Real drivers do not.
- **Only time in vehicles is counted.** Closing a street to cars can help people who walk, cycle or live there. Nothing here argues against that.
- **The city data are old.** Anaheim is from 1992. The files for Winnipeg and Barcelona give no date. They are standard test networks, with the capacities and trips their authors chose.
- **No Brazilian city is here.** The collection we used has none. A short search found no other open network of a Brazilian city with both road capacities and trips, and we did not invent one. A pointer to one would be the most useful reply to this study.
- **We tested closures one at a time, and one simple combination.** The best set of closures is a much harder search and could save more.

## Prior work

The idea and the method are not new.

- Braess (1968) described the paradox. [Steinberg and Zangwill (1983)](https://ideas.repec.org/a/inm/ortrsc/v17y1983i3p301-318.html) concluded that, under their assumptions, it is "about as likely to occur as not occur" when a route is added.
- [Youn, Gastner and Jeong (2008)](https://arxiv.org/abs/0712.1598) closed streets one by one in Boston, London and New York. They found 6, 7 and 12 whose closure cut delay. Their Boston test sends all traffic between one pair of places, and they warn that another pair can change which streets are bad. Here every pair in the trip table travels at once.
- [Bagloee and others (2014)](https://tavana.us/publications/BRAESS-TRANS.pdf) tested each of 2,975 links in another version of the Winnipeg network and found 334 that help. Closing 62 together saved 6,989 of 814,678 minutes, or 0.9%. They found none in Sioux Falls, as we do. We find a smaller share in Winnipeg. The networks differ and the paper does not give the precision of its solver, so we cannot say why.
- [Zhang (2026)](https://theses-dissertations.princeton.edu/entities/publication/22336369-59f6-4be4-84d8-dd5d1ed2d94e) reports savings of 0.02% to 0.23% for a subset of roads in Calgary, with another traffic model.

What this study adds is the full count on open networks, with solver error measured, the losers counted, and each closure tested again at other levels of demand and with wrong capacities.

## What would change this

- A model with queues and signals on the same networks where some closure saves 1% or more.
- A city network in which one closure saves 1% at every level of demand from 0.8 to 1.2.
- Counts before and after a real closure, with the number of trips measured as well as the time.

## Repeat it

Python 3.10 or newer and a C compiler called `cc`. No packages.

```sh
python -m unittest                                     # offline, about a second
python closures.py check demand levels capacity many optimum street loose idle audit cold
python report.py > closing-roads.out
```

The second command downloads about 4 MB into `data/` and takes roughly an hour on one core. Each file is checked against the version we read on 30 December 2026. `python closures.py check` alone takes a few seconds and compares our solutions with the published ones.

Every closure is in [closures.csv](closures.csv), with the node numbers of the source files. All other numbers are in [closing-roads.out](closing-roads.out). The solver is [assign.c](assign.c).

## Source

Transportation Networks for Research Core Team, [Transportation Networks for Research](https://github.com/bstabler/TransportationNetworks), accessed 30 December 2026. The data sets are for academic research, so no file is copied here. The script downloads them.

Nobody has checked these numbers independently yet.
