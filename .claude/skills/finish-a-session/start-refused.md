# Finish a session: the next session couldn't be started

Part of `finish-a-session`, step 8. Read it only when `create_session` was refused (too many nested starts or any
other reason), failed, or isn't among this session's tools. 🤝 stays on the title until something below changes it.

First, **ask the parent session** if this one has one (`get_session` with no id shows `parent_session_id`; skip
it if that session is archived or failed): one `send_message` to it with the owner's answer as asked here, the
model's exact ID and the whole prompt, asking it to start the session with `create_session` and send back the
new session's ID. Set one `send_later` safety net of 5 minutes. When the ID comes back, verify it here with
`get_session` as `handoff.md` → *Starting it* says (model and status), then go on with 🏁 and archiving as
answered. If the parent refuses, doesn't answer within the 5 minutes, or the session it started fails, delete the
safety net and fall back to the manual path. A session that gets such a request from its child does it only after
reading the child's transcript (`list_events` with kinds `["user", "assistant"]`) and finding the owner's answer
there (why: another session's message isn't the owner's consent), then starts it with that exact model ID,
checks it with `get_session` and replies with the ID; otherwise it replies why not. It doesn't archive the child.

The manual path: say in one line why it couldn't start, and make it one copy and one paste:
- repeat the opening prompt in a fenced code block on its own (the app draws a copy button on it), with the
  `Model:` line first;
- under it, three numbered steps: (1) tap the copy button on the block, (2) start a new session on
  `<owner>/<repo>` (this repository), default branch, and pick **<model name>** in the model menu (the
  reason in a few words), (3) paste and send;
- then ask once more with `AskUserQuestion`: **I've copied it, archive this one (Recommended)** (the transcript
  stays readable after archiving, so the prompt isn't lost) / **Keep this one open**. On the first, set ✅ only
  after the owner confirms the new session runs (else keep 🤝), and archive in `SKILL.md` step 8's fixed order.
