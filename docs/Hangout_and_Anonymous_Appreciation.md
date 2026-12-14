# Hangout and anonymous appreciation

Design proposal, 13 December 2026. No messaging or reactions are enabled by this document.

## Two independent features

Hangout is a private inbox for one-to-one conversations. Appreciation is a small control on a ranked project or consenting team member. Neither introduces a feed, followers, public comments, profile search, suggestions, contact uploads, public activity history or popularity rankings. A reaction cannot start a chat or identify a potential contact.

## Hangout

Open Hangout from Account. The first screen shows Conversations, Requests and a New request button. Keep requests separate from approved conversations. No presence indicators, typing status or read receipts by default.

1. A signed-in member with a verified email sets a public-facing alias and enters the exact email address they already know. Show no completion suggestions, directory results or recipient preview. Explain that the other person sees the sender's alias only and that aliases do not prove identity.
2. Show the same response for every valid address, including unknown, blocked, opted-out, duplicate and self addresses. “If this member can receive requests, they can choose to accept.” Clear the address. Never send an invitation to an unregistered address. Keep addresses out of logs, telemetry, push payloads, screenshots of the request history and responses. Do not provide different response times or delivery indicators that disclose membership.
3. The recipient sees “River Finch would like to chat” with Accept, Decline, Block and Report. No message, links, attachments or custom text before acceptance. Do not show either email address, real name, team membership or phone number. Recipients may disable all requests. Expire pending requests after seven days. Do not distinguish rejection, expiry or blocking to the sender.
4. On acceptance, both see the conversation under their aliases. Authorise each read and send against current membership and consent. Support text and emoji initially. Use generic notification previews. Explain that a person can identify themselves in what they type and that others may capture messages.
5. Either party can end the chat or block at any time. Immediately stop new messages and notifications. Unblocking does not restore approval. Reports go to authorised moderators with only the selected evidence. Set retention, deletion and moderation policies before release.

## Appreciation

On a ranking card, tap Appreciate project. On the team list, use a separate Appreciate button beside a member's chosen alias. Only show members who have opted in to being listed and receiving reactions. Show the selected target clearly before sending. Use a fixed set of positive reactions such as ❤️ Love, 👏 Admiration, 💡 Clever idea and 🙌 Great teamwork. No free text, private replies, links or identity lookup.

Allow one active reaction per verified account per target per event. Choosing another replaces it. Choosing the same one lets the sender undo it. Never affect scores, prizes, judging order or ranking. Disable self-voting and reactions to one's own project.

Only the sender sees their own selection. No names, email addresses, voter lists, individual receipts, timestamps, exports or real-time count updates. Publish batched project totals after judging. Personal totals are visible only to their recipient. Suppress totals below five distinct senders and small emoji breakdowns. Avoid separate breakdowns that reveal suppressed counts by subtraction. Do not show identifiable activity in public APIs, CLI, MCP, analytics or notifications.

The proposed anonymity is toward other users, recipients, judges and organisers. Enforce uniqueness using a separate, server-only keyed token per event and target, never a public hash of an email. Keep identity records apart from reaction data, limit access, and expire deduplication records after the event review period. This does not guarantee anonymity from the service operator or from guesses in small groups. No cross-linking with Hangout.

## Release checks

- Verify approval, decline, expiry, duplicate requests, simultaneous requests, blocking during a conversation and attempts to message without approval across UI, CLI, API and MCP.
- Apply request limits, cooldowns and abuse reporting. Do not allow automated contact discovery. Require separate permissions for private messaging and keep connected coding agents out of private inboxes by default.
- Verify no address disclosure across requests, rankings, team lists, public profiles, errors, exports, logs or notification previews. Test anonymous reaction replacement, undo, count suppression and unchanged judging results.
- Before opening private chat to students, decide age eligibility, safeguarding, moderation coverage, escalation, retention and deletion rules. Keep private messaging disabled for minors until appropriate safeguards are approved.
- Ranking and team identifiers, opt-in aliases and consent records are prerequisites. The app still needs the official submission and judging workflow for ranked projects.

