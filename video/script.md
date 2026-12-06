# Video script

The video has two parts:

1. **Talk** (about 7 min): the slides, recorded by the presenter. The lines below are what to say, slide by slide. Short sentences, written to be spoken; read them aloud once and change any word that does not sound like you.
2. **Demo** (about 5 min): the screen recording of the app on AWS, built from `5.mini-project/demo-video/` (outside the repo). Its timeline and suggested voice-over are in `demo-script.md` next to the rendered video.

Order in the final cut: slides 1–10, then the demo, then slides 11–15.

## Talk, slide by slide

| # | Slide | Time | What to say |
|---|---|---|---|
| 1 | Title | 0:15 | Hi, we are team S3curity. Our project is a course registration system on AWS, and the question behind it is simple: what does it take for an app to really be elastic? |
| 2 | Registration Opens | 0:30 | Think about registration day. Ten thousand students, ten seconds. Then almost nothing for the rest of the term. The cloud is made for this kind of load: add resources when it rises, remove them after. So why not just add more servers? That is the question for the next ten minutes. |
| 3 | What Must Never Happen | 0:30 | First, what does failure look like? Two ways. The system crashes, and a student gets an error without knowing if they have a seat. Or the system is wrong: fifty-one students in a fifty-seat class. The second one is worse, because it looks like success. Every design today is judged on these two rules. |
| 4 | Attempt 1: Go Serverless | 0:30 | Our first attempt is what most people would build. Browser, API Gateway, Lambda, DynamoDB. Lambda runs one copy per request and adds copies in seconds, so capacity follows the burst and nothing runs between rounds. The logic is simple: read the free seats, and if one is left, write the registration. |
| 5 | Two Students, One Seat | 0:40 | And this is where it breaks. Student A reads one seat left. Before A writes, student B also reads one seat left. Both write. The class now has fifty-one. With one user you never see it. With hundreds of parallel copies it happens all the time: at ten thousand students we measured six thousand six hundred extra seats. Rule two is broken. |
| 6 | Check and Write Together | 0:35 | The fix is to remove the gap. We let the database check and write in one step: a conditional transaction that only adds the student if a seat is still free, and only if they are not registered yet. Two requests can no longer take the same seat, and a double click still gives one seat. This is Stage 2, and overbooking drops to zero. |
| 7 | The Database Chokes | 0:35 | Now we push harder. Lambda scales out, as promised, and every copy writes to the table at once. But our table takes twenty-five writes per second. It throttles, Lambdas wait and retry, they pile up until Lambda hits its own limit, and requests fail. At ten thousand students, sixty-one percent of Stage 2 requests failed. Rule one is broken. |
| 8 | Let a Queue Absorb It | 0:40 | We cannot make the table infinitely fast, so we stop the burst from reaching it all at once. The receiver puts each request in an SQS queue and answers immediately: accepted. Five workers take requests from the queue at a rate the table can handle, using the same atomic write. The burst waits in the queue, not in the database. This is Stage 3. |
| 9 | The Final System | 0:30 | Here is the full system. Sign-in with Cognito, pages from CloudFront, the queue and workers in the middle, a status endpoint the page polls for the result, and a dead-letter queue so no request is lost silently. All three Stages run side by side in one deployment, built with one CDK command. |
| 10 | See It Run | 0:10 | Let's see it running. *(Cut to the demo.)* |
| — | **Demo** | ~5:00 | See `demo-script.md`. |
| 11 | Scoreboard | 0:30 | Back to our two rules, measured at ten thousand students. Stage 1 never crashes, but it overbooks. Stage 2 never overbooks, but it crashes. Only Stage 3, with both the atomic write and the queue, keeps both rules. |
| 12 | Nothing Is Free | 0:35 | The price is waiting. Stage 3 accepts a click in under a second, but at ten thousand students the last results take minutes. And more workers is not the answer: with ten workers the table throttled again, and the median wait went up. Five was the sweet spot for our table. |
| 13 | Three Lessons | 0:35 | So, three lessons. Serverless scales compute, not everything behind it. Correctness needs one atomic step. And a queue trades waiting for survival. Elastic is not a feature you switch on. It is a design. |
| 14 | What's Next | 0:20 | Next, we would push results over WebSocket instead of polling, which is most of Stage 3's cost, shorten the retry delay, and let the table scale too where we can. |
| 15 | Q&A | 0:05 | Thank you. We are happy to take questions. |

Talk total: about 7 minutes; with the demo about 12 minutes.
