# Interlock

Play an ascending guitar against a descending bell. Both producers send requests to one player. Change the order in which the player takes requests and listen for the guitar on the second downbeat.

From the [studio root](../README.md), run `python -m score.interlock` and open the printed address. Python prepares the scheduling comparisons and samples. The browser plays them locally on the Web Audio clock.

## Can both requests make it?

1. Press **Play**. Select **G5**, the fifth guitar request. With arrival seed 19, round robin gives the bell a turn at step 8. B6 takes it. G5 misses its deadline and the second bar starts with a rest in the guitar.
2. Select **Earliest deadline first**. G5 goes first at step 8. B6 can wait until step 9 and still play at step 11. The bell’s average queue wait increases even as the duet misses fewer notes.
3. Set **Deadline ties** to **Bell**. G1 and B1 arrive together at step 0, their shared deadline. B1 gets the only turn and plays at step 1. Switch **Release** to **Pair barrier** and both steps fall silent.
4. Switch off **Backing** and stall the consumer. The metronome keeps counting. **Restore** brings back the opening arrangement. Live changes enter on the next available bar.

## Follow a request

The two-bar simulation repeats the same arrivals for both policies. A step lasts 250 ms. Requests can arrive during the count-in, before step 0. The bell producer can add one or three steps to its arrival time. Both requests in a pair must reach the player by the guitar’s step.

At each step the scheduler checks the take and cancellation, rejects late arrivals, then admits requests in arrival and slot order until the queue fills. The consumer can dispatch one request on its turn. Waiting requests expire after their last eligible turn. Try **Old reply for B5** to trace an earlier take, or cancel all the bells in bar two.

Round robin alternates lines when both have work. The deadline scheduler builds a heap from at most four waiting requests. Its key uses the deadline, preferred line, arrival and unique slot, so Python can break ties before comparing request objects. Change just the preferred line in the [executable example](interlock.py) and predict the winner before running `python -B -m unittest discover -s tests -p test_interlock.py`.

Wait measures arrival to dispatch for each line, including replies held back by the barrier. Misses count empty duet slots. Longest rest follows those slots across the loop boundary. The backing and metronome run separately.

## Where the comparison ends

[Relay](relay.md) explores how workers hand off a phrase. Here the player picks one request on a turn. In model serving, continuous batching can change which requests share the next inference iteration. A serving engine can also share a token budget between processing new prompts and generating more tokens for active requests. Compare [Orca’s iteration scheduling](https://www.usenix.org/conference/osdi22/presentation/yu) with [vLLM’s scheduling tradeoffs](https://docs.vllm.ai/en/stable/configuration/optimization/).
