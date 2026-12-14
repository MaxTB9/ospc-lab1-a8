<!-- Claude (Anthropic) drafted a first version of this section; Max suggested corrections and four sentences; Abdelaziz checked the numbers against results/toronto-instances.csv and results/scaling-43290.csv. Owned by Abdelaziz. -->

## Question, data and workload (Abdelaziz)

**Question.** We want to know how fast simulated annealing can build exam timetables, and whether running many runs side by side on a cluster makes it practical. The answer is for a university exam office that wants to compare many timetables before publishing one.

**Data.** We use the Toronto benchmark (Carter, Laporte and Lee, 1996), 13 public exam datasets. Our main dataset is uta-s-92: 638 exams, 21,329 students and 35 slots, where about 12% of exam pairs share a student. All 13 are in results/toronto-instances.csv. Our generator (src/generator.py) builds reproducible synthetic instances of any size from a seed, so we can test other problem sizes.

**Workload.** One annealing run cannot be split, because each step depends on the one before it. Many runs are independent, so they can go side by side. The job is CPU-bound: system time is at most about 2% of the CPU time, and one Python process gets 99% of a core (results/os-toronto.txt). Our job of 4,096 runs takes 915.7 s on one core (job 43290).

**Value.** An exam office can compare many timetables in 29 seconds on 32 cores instead of 15 minutes, for the same total compute.
