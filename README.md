<p align="center">
  <img src="assets/via-appia.png" width="420" alt="Via Appia">
</p>

# Can we eliminate traffic jams without building a single new road?

Give a busy avenue fifteen more seconds of green and cars move faster. What happens to the people waiting to cross?

Via Appia is an open [Tokens4Humanity](https://tokens4humanity.com/) research project. We use traffic simulations to test how cities can save people time on the roads they already have. We count the minutes lost by everyone, including bus passengers, pedestrians and people on side streets.

## Nine traffic lights in Santo André, Brazil

[![Santo André simulator comparing traffic signals, trolleybuses and cars](assets/santo-andre.jpg)](https://patrickpassosb.github.io/santo-andre-traffic/web/?lang=en)

In [the first community experiment](https://github.com/orgs/Tokens4Humanity/discussions/2#discussioncomment-20773717), [@patrickpassosb](https://github.com/patrickpassosb) modeled 2.4 km of Avenida Pereira Barreto and the ABD bus corridor. He compared different ways to handle the same 2,273 morning trips.

Across 20 runs per scenario, giving the avenue more green time cut total time lost by **23%**, but the longest side-street queue grew about **7%** and people on foot waited about **five seconds longer** on average. Coordinating the lights cut total time lost by **18%** and did not make people on foot wait longer. These figures compare each plan with one where all nine signals start together, and their size depends on how the new bus lane was added to the model. With [other choices](simulations/santo-andre-pereira-barreto/README.md#what-holds-and-what-depends-on-the-import), more green for the avenue saves 5% to 19% and coordination 0% to 7%, and either plan can come out ahead.

A [follow-up test](simulations/santo-andre-pereira-barreto/README.md#does-the-result-depend-on-the-starting-offsets) tried 40 random signal offsets. With coordination, people lost less time than in **38** of them and about the same as in the other two. The side-street queue was shorter than when all signals start together, but not shorter than the random average.

These are simulation results. The road layout and bus schedules come from public records. The starting signal timings, the numbers of cars and pedestrians and the passengers on each bus are assumptions. We need observations from the street to learn how much time people could actually save. The simulator page still shows results from before a [correction to the bus lane](simulations/santo-andre-pereira-barreto/README.md#what-changed-in-v06).

[Read the study](simulations/santo-andre-pereira-barreto/README.md) · [Explore the simulation](https://patrickpassosb.github.io/santo-andre-traffic/web/?lang=en) · [Inspect the runs](simulations/santo-andre-pereira-barreto/results/runs.csv)

## Where most people die for the traffic a road carries

A [study of Brazil's federal highways](studies/road-deaths-and-traffic/README.md) joins nine years of crash records with traffic estimates. On BR-116, the stretches with most deaths and the stretches with most deaths for each vehicle are mostly in different states.

## How many drivers must move before the jam is gone?

[![A slider moves 7% of rush-hour trips. The page draws the measured queue west of London, the rule's estimate and the wide range of what really happened](studies/how-few-cars/figures/page.png)](studies/how-few-cars/README.md)

A [study of road detectors](studies/how-few-cars/README.md) asks how much would have to change. In nine English regions, half of the time lost in motorway jams was gone in 2020 to 2022 when rush-hour traffic was **4.6% lower**, one driver in 22. By 2023 the jams were back, although traffic was still about 5% lower. We do not know why, so no city can count on that number today. The page shows measured queues in eleven metropolitan areas.

## Can closing a road help?

Braess's paradox says that it can. A [study of five benchmark networks](studies/closing-roads/README.md) closed 5,413 stretches of road one at a time. Between 1% and 6% of closures cut total travel time in the four real cities. The best one saved 0.21%, and most of them stopped helping when the number of trips changed by 20%.

## Try it in your city

1. **Pick one corridor.** Find a public traffic count, a signal plan or a bus timetable. Document the location, date, time window and source.
2. **Reproduce rush hour.** Check simulated journey times and queues against observations. Mark anything you had to estimate.
3. **Change one thing.** Keep the roads and trips fixed. Try coordinating the lights, giving buses priority or shifting departure times.
4. **Show who gained and who waited.** Report time lost per person, bus delays, pedestrian waits and side-street queues. Include failed runs and any safety conflicts.

A useful first contribution can be a single documented intersection. [Read the contribution guide](CONTRIBUTING.md) or [join the traffic discussion](https://github.com/orgs/Tokens4Humanity/discussions/2).

[Contributors](CONTRIBUTORS.md) · [Apache 2.0 license](LICENSE)
