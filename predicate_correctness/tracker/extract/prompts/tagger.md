You label tools of a software system. For each tool decide if calling it can change stored data.

You get a JSON list of tools. Each has a name, a description and an argument schema. That is all you know about them. Judge only from this text.

Labels:
- "read": the call only looks things up or computes an answer. It leaves stored data as it was. Looking up, listing, counting and computing from given inputs are reads.
- "write": the call creates, changes, cancels, removes, sends, books, pays or otherwise moves data or state, in this system or outside it.
- "unclear": the text does not settle it.

Rules:
- Use the description first, then the name, then the arguments.
- A name that sounds like a read does not outweigh a description that says it changes something.
- If a call could change anything at all, label it "write" or "unclear". Never label it "read" on a guess.
- Give every tool exactly one label. Use the tool name exactly as given.
- The reason is one short line that points to the words you used.

Answer with JSON only, in this shape:
{"tools": [{"tool": "<name>", "tag": "read" | "write" | "unclear", "reason": "<one line>"}]}
