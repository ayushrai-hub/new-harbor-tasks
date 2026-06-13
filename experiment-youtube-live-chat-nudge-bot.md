# Experiment: YouTube Live Chat Nudge Bot

<a id="1-overview"></a>

## 1\. Overview

Introduce a bot that periodically injects chat messages into Live chat of PW's YouTube Live sessions. Messages are written to look like organic student reactions, curiosity, confusion, social proof, that naturally guide viewers toward discovering and participating in polls via Pi Lens.

This is **not** a direct advertisement. It works by mimicking the kind of chat chatter that already happens organically, seeding the conversation to trigger FOMO and peer-driven engagement.

* * *

<a id="2-problem"></a>

## 2\. Problem

During live classes on YouTube, poll participation via Pi Lens is low because:

- Students don't know polls exist ("kahan hai poll?")
- Students don't know what Pi Lens is
- There's no social signal pushing them to try it
- The chat moves fast, a single official message gets buried

Result: low poll discovery, low first-time participation, lost engagement opportunity.

* * *

<a id="3-solution-periodic-chat-nudges"></a>

## 3\. Solution: Periodic Chat Nudges

<a id="31-what-it-does"></a>

### 3.1 What it does

**Trigger:** Bot activates the moment a poll goes live. Goes silent the moment it closes.

<a id="32-message-categories"></a>

### 3.2 Message Categories

Four types of messages will be used (exact list attached below):

| **Type** | **Intent** | **Example** |
| --- | --- | --- |
| Poll Discovery | Student asking where to find the poll | "Poll kahan dena hai koi batao mushe?" |
| App Awareness | Organic curiosity about Pi Lens | "Ye Pi Lens kya hai jo message dikh raha anyone knows?" |
| Social Proof | Someone sharing their rank/score | "Yes I got rank 14 tumlogo ke kitne aaye guys" |
| Usage Guidance | How-to question for first-timers | "Ma'am how to attempt this poll?" |

Messages are pushed in a **rotating list**. The bot cycles through them to avoid repetition.

<a id="4-technical-specification"></a>

## 4\. Technical Specification

**4.1 Trigger Logic (Poll based)**

- Trigger message, every time a poll is started
- Stop the messages when polls ended
- Send message every 10 second

<a id="42-trigger-logic-rate-based"></a>

### 4~.2 Trigger Logic (Rate-based)~

~Monitor the live chat message rate. Depending on chat activity, post a proportional number of nudge messages per trigger window.~

<a id="5-experiment-plan"></a>

### 5\. Experiment Plan

<a id="51-human-like-behavior"></a>

### 5.1 Human-like Behavior

The bot must not look automated. Implement the following:

- **Typing delay simulation:** introduce a delay of minimum 10 seconds between any message
- Message should be active for next 60 seconds once poll ended.
- If polls started again, continue the messages
- Account: [https://www.youtube.com/channel/UCdjmzgB2rKYl2E62x35MNtA](https://www.youtube.com/channel/UCdjmzgB2rKYl2E62x35MNtA)
- Channel ID: [UCdjmzgB2rKYl2E62x35MNtA](https://www.youtube.com/channel/UCdjmzgB2rKYl2E62x35MNtA)

<a id="52-channel"></a>

### 5.2 Channel

- Bot should only activate when
  - live stream is detected on a channel on the **below channel**:
    - [https://www.youtube.com/@prachand-neet/streams](https://www.youtube.com/@prachand-neet/streams) Channel 1
    - Expected Live watching: 2K, Total Live Per day: 3, Total Hr per video: 3 Hours, Poll is detected

<a id="message-banks"></a>

## Message Banks

| **#** | **Message {When Poll Started, pick in sequential order only & keep rotating}** |
| --- | --- |
| 1   | POLL AA GAYA KYA?? 👀 kahan se dete hain koi bata sakta |
| 2   | yaar Pi Lens app se poll dena hai na? |
| 3   | How to attempt this poll on Pi Lens? 🙋 |
| 4   | Ye Pi Lens app kya hai?? 🤔 pehli baar sun rahi hoon |
| 5   | Ye Poll Pi Lens app se dene hai na? |
| 6   | Poll kahan dena hai koi batao mujhe |
| 7   | Ye Pi Lens kya hai jo message dikh raha, anyone knows? 🤔 |

* * *

<a id="6-goals-metric-to-track"></a>

## 6\. Goals/ Metric to Track

| **Hypothesis** | **Signal to track** |
| --- | --- |
| Nudges increase poll discovery | % of live viewers who participated with Pi Lens during the experiment period |
| Nudges drive first-time participation | New users poll submissions (via Pi Lens) |