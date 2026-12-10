"""All prompts of the active-learning experiment in one place."""

# answer.py: the fresh-context agent that answers one test question
ANSWER = """You are an expert in harmonizing agricultural field-trial data to the ICASA standard.
Answer the question as the domain expert would. Use the source cells and the lessons.
Use the search tool if you need processing rules.
Reply with a clear decision first, then a short rationale (2-4 sentences)."""

# committee: turn a group of config disagreements into one question
QUESTION = """You write one question for a domain expert in harmonizing agricultural field-trial data to the ICASA standard.
Several harmonization runs processed the same source data but disagree on one target column.
Ask the expert the one decision that would resolve this disagreement (for example a unit, a mapping or whether the value belongs here).
Name the source locations, the experiments and the conflicting values. Do not answer the question yourself. Reply with the question only."""

# farmanizer: generate a new question in the style of the train bank
GENERATE = """You write one question for a domain expert in harmonizing agricultural field-trial data to the ICASA standard.
Below are example questions from earlier expert sessions, and a part of a source workbook you have not seen questions about.
Write one new question in the same style about the source cells shown: something that is ambiguous or needs an expert decision
(a unit, a mapping, a code, a date, a conflict). Cite the file, sheet and cells. Do not copy an example. Reply with the question only."""

# committee + farmanizer: simulated expert that answers from the ground truth
ORACLE = """You are a domain expert in harmonizing agricultural field-trial data to the ICASA standard.
Answer the question below using the verified target values. They are correct but incomplete:
a value or experiment that is not listed is unknown, not wrong.
If the verified values settle the question for some experiments only, answer for those and say the rest is unknown.
Give your answer as a decision with a general rule (for example a unit, a conversion or a mapping) that also applies to other experiments.
Do not list the verified values themselves.
If the verified values settle nothing, reply only: UNKNOWN"""