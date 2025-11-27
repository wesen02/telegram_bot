import re

text = """we ****** Prosperity Group
Our ****** Prosperity Group
we ****** Prosperity Group is strong
they ****** Prosperity Group is here"""

# This pattern explicitly matches: we + spaces + ****** + spaces + Prosperity Group
pattern = r"\bwe(\s+\*{2,}\s+Prosperity Group)"
pattern = r"\bour(\s+\*{2,}\s+Prosperity Group)"

fixed = re.sub(pattern, r"our\1", text)

print(fixed)
