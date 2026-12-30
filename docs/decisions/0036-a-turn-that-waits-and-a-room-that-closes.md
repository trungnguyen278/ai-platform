# 0036 — A turn that waits for the user, and a room that the cloud closes

- **Status:** Proposed, 2026-12-30, delegated: the coordinator's brief of 2026-12-30 asks for a bound on a turn that the model keeps open, and for what a device does when the cloud closes its room.
- **Date:** 2026-12-30
- **Amends:**
  - [ADR-0026](0026-voice-conversations-across-the-sides.md), decision 1.2, where "A model that says it waits for more (`waitingForInput`) keeps the turn open": it does so for `input_wait` at most (decision 1);
  - its decision 1.4, which gives a dropped turn one of two reasons: `unfinished` is a third (decision 1);
  - its decision 1.5, which counts a dropped turn as silence for `idle`: a turn that a new one ends while it is open counts so too (decision 2).

## Context

- **A turn that waits has no bound.** Gemini says with `waitingForInput` that it "is not generating content because it is waiting for more input from the user, e.g. because it expects the user to continue talking" (Live API reference). ADR-0026 keeps such a turn open, and names no bound. A device counts no silence while a turn is open, so when the user says nothing more, only `longest`, 15 minutes, ends the conversation, with the microphone streaming (the review of ai-cloud#90, finding 4).
- **Others bound the same wait:**
  - OpenAI's semantic turn detection waits 2, 4 or 8 s at most, 4 s by default;
  - Deepgram's Flux ends the turn after 5 s of silence by default, "regardless of confidence";
  - LiveKit Agents waits 3 s at most by default.
- **An end takes two channels.** The cloud ends a conversation on the control channel, then closes its LiveKit room. ai-cloud closes it once the device left it, or 2 s after the end ([ai-cloud ADR-0032](https://github.com/trungnguyen278/ai-cloud/blob/main/docs/decisions/0032-the-agent-process.md), decision 5), and a Drop In's at once. A device that sees its room go first reports `media_lost`, and tells the person of a loss that did not happen.
- **LiveKit tells the two apart.** It disconnects a participant with a reason: `ROOM_DELETED` when "RoomService.DeleteRoom was called", which takes the grant `roomCreate`, "Permission to create or delete rooms". Its clients pass the reason on to the application, that for the ESP32 among them. LiveKit Agents acts on it: a participant who goes with `ROOM_DELETED` ends the agent's session, as one who leaves by themselves does, and one whose connection was lost does not.

## Decision

1. **A turn that the model keeps open is dropped `input_wait` after the end of the user's speech.**
   - **5 s,** a setting of the cloud. It is no longer than the least `idle` that the robot lets its owner choose, 5 s, so that, but for the moment in which the cloud finds the end of the speech, this wait never keeps the microphone open after the last word for longer than the silence that the owner chose. It is also Deepgram's default, and between OpenAI's 4 and 8 s.
   - **It costs little when it is short.** A dropped turn stays in the model's context, so when the user goes on after 6 s, in a new turn, the model still has both parts.
   - **From the end of the speech,** the clock that `answer_wait` has too, and not from the model's message, so that a model that says again that it waits does not make the wait longer. It runs in place of `answer_wait`. When the model says only after `input_wait` has passed that it waits, the cloud drops the turn at once. What the user says within the wait belongs to the same turn, and when they stop, `answer_wait` runs again.
   - **Its reason is `unfinished`,** with words or without, and it leaves the conversation to `idle`, towards which the whole turn counts, as every dropped one does. So the conversation ends with the drop when the speech ended at least `idle` less `input_wait` after the last answer, or after the opening while none has come. That is 5 s at the robot's 10 s, and no time at all at its least, 5 s. `not_for_device` would say what the model did not find, since it expects more, and would end a conversation whose first turn it is (ADR-0026, decision 1.6).
2. **A turn that a new one ends while it is open counts as silence for `idle`,** as a dropped one does, since nobody was answered. ADR-0026 has a television that the cloud never answers end the conversation "`idle` seconds after the last answer". Without this rule, the turns that a television's next words end would not count. One that talks on before every verdict still holds the conversation until `longest`, since a device ends none for a silence while a turn is open.
3. **A room that the cloud closed is an end whose reason is on its way.**
   - **The device** waits up to `end_timeout` for the `conversation.end` and takes it as any other. It streams nothing meanwhile, and tells the person of no loss. The wait is 5 s, as for `conversation.start`: both are one message on the control channel.
   - **With no end by then,** it reports `media_lost`. If the cloud has ended the conversation, that report crosses the end and is ignored. If it has not, as when someone closed the room by hand, the media is lost indeed.
   - **The cloud** ends a conversation before it closes its room, and sends the end at once. It waits `close_delay`, 2 s, before it closes a room that the device has not left, for the devices of 3.18 and before. A Drop In has none: a person must not hear the device past the end, for the 2 s that a device whose control channel is down would give them (PRIV-1).

## Alternatives considered

| Alternative | Why not |
|---|---|
| Leave a waiting turn to the device's `longest` | 15 minutes of an open microphone with nobody speaking (PRIV-1). |
| Have the device count silence while a turn is open | It cannot tell a turn that waits from one whose user still speaks, or whose answer is slow. The cloud can. |
| Bound the wait from the model's message | The message comes at the model's pace, and each new one would make the wait longer. |
| Make the model answer at the bound, as OpenAI's and Deepgram's turn detection do | Theirs decide when a turn ends, before the model hears it. Here the model has heard it and chose to wait. |
| Drop the waiting turn as `not_for_device`, with no third reason | It would end a conversation in which the user paused in their first sentence, whatever its `idle`, and say that they did not speak to the device. After `unfinished`, `idle` decides. |
| Have the device take `ROOM_DELETED` as a `done` of its own | An end such as `error` or `limit_reached` gets a cue, which the device could then not give. |
| Send the end in the room too | Two messages for one end, and a Drop In's room has none. |
| A longer delay before the cloud closes the room | It only makes the race rarer, and lets a Drop In be heard for longer. |

## Consequences

- Positive:
  - a turn with nobody speaking is bounded, by `answer_wait` or `input_wait`;
  - a device tells of a loss only when there is one, in whichever order the two channels bring the end;
  - no message changes shape.
- Negative / accepted trade-offs:
  - a user who pauses for more than 5 s in the middle of a sentence sees the device go back to listening, and their next words are a new turn; when the turn used up `idle`, the conversation ends there, and they wake the device again;
  - a device whose control channel is down as the cloud ends a conversation shows its cue up to `end_timeout` after the room closed.
- Follow-up:
  - **here:** the cloud link 3.19, with this ADR;
  - **ai-cloud:** `input_wait` and the reason `unfinished` in its `Turns`, before an engine says that it waits. It closes its rooms as decision 3 asks already;
  - **ai-robot:** the wait of decision 3 in its `room.py`, which takes every disconnection for `media_lost`, and in its `voice.py`, which shows until the end that it listens, and ignores a wake word; decision 2 in its `voice.py`, which drops the time of a turn that a new one ends, with `idle` and `nothing_heard` checked only while no turn is open; and there too, an answer whose `turn` is `null` leaves an open turn open.

## References

Read 2026-12-30:

- Gemini: [Live API reference](https://ai.google.dev/api/live), `waitingForInput`.
- OpenAI: [`realtime_audio_input_turn_detection.py`](https://github.com/openai/openai-python/blob/main/src/openai/types/realtime/realtime_audio_input_turn_detection.py), `eagerness`: "`low`, `medium`, and `high` have max timeouts of 8s, 4s, and 2s respectively".
- Deepgram: [Flux's configuration](https://developers.deepgram.com/docs/flux/configuration), `eot_timeout_ms`.
- LiveKit:
  - [`turn.py`](https://github.com/livekit/agents/blob/08db4e9/livekit-agents/livekit/agents/voice/turn.py), `max_delay`, and [`room_io/types.py`](https://github.com/livekit/agents/blob/08db4e9/livekit-agents/livekit/agents/voice/room_io/types.py), `DEFAULT_CLOSE_ON_DISCONNECT_REASONS`, of LiveKit Agents;
  - [`livekit_models.proto`](https://github.com/livekit/protocol/blob/91582ac/protobufs/livekit_models.proto), `DisconnectReason`;
  - [`livekit_types.h`](https://github.com/livekit/client-sdk-esp32/blob/5c81f8a/components/livekit/include/livekit_types.h), `LIVEKIT_FAILURE_REASON_ROOM_DELETED`, of the ESP32's client;
  - [Connecting](https://docs.livekit.io/intro/basics/connect/), Automatic disconnection, and [Tokens & grants](https://docs.livekit.io/frontends/reference/tokens-grants/), `roomCreate`.
- ai-cloud cdafc9c: `src/ai_cloud/conversation/domain/turns.py`, `src/ai_cloud/conversation/service/closing.py`, `src/ai_cloud/drop_ins/api.py`.
- ai-robot b02cfc2: `software/src/ai_robot/modules/voice.py`, `software/src/ai_robot/adapters/websocket/room.py`, `software/config/base.toml` (`idle_least`).
