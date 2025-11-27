import re

import re

def text_cleanup(translated: str) -> str:
    # 1. Replace ", and" → " and"
    translated = translated.replace(", and", " and")

    # 2. Replace 【 】 → [ ]
    translated = translated.replace("【", "[").replace("】", "]")

    # 3. Remove "the " before Athena (case-insensitive)
    translated = re.sub(r"\bthe\s+Athena\b", "Athena", translated, flags=re.IGNORECASE)

    cleaned_lines = []
    for line in translated.split("\n"):
        stripped = line.rstrip()

        # --- Rule 1: leading solid bullet → middle dot ---
        if stripped.startswith("•"):
            stripped = "·" + stripped[1:]

        # --- Rule 2: ensure spacing after leading middle dot ---
        if stripped.startswith("·"):
            content = stripped[1:].strip()
            stripped = f"· {content}"

        # --- Rule 3: remove trailing solid bullet ---
        stripped = re.sub(r"•\s*$", "", stripped)

        cleaned_lines.append(stripped)

    return "\n".join(cleaned_lines)


text = """【Important Reminder】
With the successful completion of our Athena System’s Ultimate Stress Test, our token has achieved a historic breakthrough!   Since launching the Market Value Management Plan, the token price has continued to climb steadily and has now officially surpassed the $3 mark.   Since we first recommended adding it to the portfolio, the cumulative gain has reached 200%. This is the fruitful result of our shared strategic judgment and execution, and it is a true reflection of our Athena System’s strength!

Now, we are about to enter the final sprint phase before the official launch of the Athena System.   As the core asset in this major transformation, the token is poised for a new round of explosive gains at this critical moment.   To honor our commitment to reward every supporter, help more friends improve their quality of life, and achieve a leap in wealth, we officially announce:

Token Market Value Management Plan 2.0 is officially launching!

2. The powerful support of the Athena system:
Our Athena system has been validated multiple times, proving its outstanding performance in the crypto market. Whether it’s trend capture, short-term signals, or compounding trading models, it has demonstrated extremely high profitability. Let the “Thanksgiving Profit Plan” help you maximize the utility of your capital!"""

print(text_cleanup("• Post-Thanksgiving Market Momentum •"))