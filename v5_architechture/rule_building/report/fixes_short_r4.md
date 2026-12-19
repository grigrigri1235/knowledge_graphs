# Fixes from review_short_r4 that full/ also needs

For the full editor. Format: block id: problem -> fix (exact sentence). Find each spot by grep on the quoted sentence: full/ was being edited while this was written, so line numbers are left out. Use the same wording so both versions read as one text. Status at 2026-12-19: full/ already has the B1 fixes and the 7.1 part of B3. B2 differs in wording (see B2). B4 and B5 are not yet in full/.

## B1: "build" used before it is defined

- 0.2: the Point box uses "the build" before any definition. -> Replace "the steps that need it are blocked, or the build fails." with "the steps that need it are blocked, or none of the rules is used."
- 1.3: "fails the build" comes before the definition in 2.2. -> Replace "v5 builds the rules from three inputs only: the policy text, the database records and the tool schemas." with two sentences: "The \emph{build} makes the rule files from the policy, once per domain." "Its only inputs are the policy text, the database records and the tool schemas."
- 2.2: second definition of build. -> Replace "The \emph{build} is every stage before the guard. It makes the rule files from the policy, once per domain." with "Every stage before the guard is part of the build." Run time stays defined in 2.2.

## B2: the report never says what a failed build does

- 1.3, after "It never lets the step through.": "fails the build" has no consequence, so a dropped rule looks unguarded. -> Add "A failed build ends with an error." "Its rule files are not used."
- Full now reads "A failed build stops with an error." "The guard does not use its rule files." Change both to the short wording. "Its" there can be read as the guard's files. "Stops" clashes with full 7.1, where "stops the build" is the early abort and "fails the build at its end" is a gate.
- 7.6: "A failed build still writes all its files." Keep it. It does not clash with 1.3 (written is not used). Do not restate "not used" there (rule 3). Short 7.2 is unchanged.

## B3: "fixed in the prompt"

- 7.1 "What the prompt asks": "A fault that comes only from what the model writes is fixed in the prompt, not in code." overstates what a prompt does. -> Full already reads "For a fault that comes only from what the model writes, code adds no default or override." "The prompt asks the model to avoid the fault instead." That is fine.
- 7.1 "What stays open": keep "A prompt line lowers the chance of each one. It does not rule it out." The box item "The prompt asks" already says "No code stops a mistake". So the design is said once across the three places. Do not add it again.
- Short now reads (short/sec_7.tex): "Seven faults in LLM output still get past every code check." "For each one, the prompt asks the model to avoid it." "That lowers the chance of the fault." (No "No code stops it": the first sentence already says it.) The short "For example, ... yes allows" sentence moved after the NOT fault: "Here the prompt asks for every question to be worded so that ``yes'' allows, with no NOT in front." Full already has this in its prompt list, so full needs no change for it.

## B4: tagger effect rule is circular

- 3.5: "The effect is the tag, if code accepts the tag." "Otherwise the tool is a write with \emph{unknown effect}." "So an unclear tag always gives a write with unknown effect." loops and repeats itself. -> Replace the sentence "A tool's \emph{effect} is what it does to stored data." and those three sentences with:
  "A tool's \emph{effect} is what it does to stored data: read, update or create."
  "Update and create are writes."
  "A tool is a read tool only if its tag is exactly ``read''."
  Then keep full's "For an update the tagger also gives two names: the \emph{target argument}, ... and the \emph{target type}, the type of that row." (it defines both terms). After it add:
  "Code accepts an update tag only when the target argument holds an id of the target type."
  "It accepts a create tag only when O holds the type the tag names."
  "Every other tool is a write with \emph{unknown effect}."
  Then "Each answer has a one-line reason." Full may replace the two "Code accepts" sentences with a pointer to its "From tag to effect" table, so the checks are not stated twice.

## B5: repeated goal sentence

- 1.3: "Fail closed is the goal, not a result." repeats "The second goal is". -> Cut it. Then "Section 7 says where code makes it hold." -> "Section 7 says where code makes a fault fail closed." ("every fault" would clash with the next sentence, "where v5 can still fail open".) ("it" lost its referent.)
