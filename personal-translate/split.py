import os
from openai import OpenAI

text = """【亲爱的朋友们，请务必特别留意！
感恩节结束后，我们将正式推出一项重磅级的回馈福利，而这项福利与 Athena 的“上市计划”息息相关—— Athena 区域代理人计划 即将全面启动！

正如大家所知，Athena 系统即将迎来正式上市的历史性时刻，而上市后的巨大价值增长，我们将与每一位坚定支持我们的伙伴共同分享。这不仅是数字上的收益，更是我们携手创造的时代成果！在我们眼中，你们不仅是学员，更是 Athena 的战略合伙人，是最重要的创富力量。未来的财富机遇，我们将与所有志同道合的伙伴共同把握，共创属于我们的辉煌时代！

请注意——
感恩节盈利计划是进入区域代理计划的重要前置条件。
同时，感恩节期间银行即将暂停服务，节后市场将会迎来短暂但极为宝贵的黄金窗口期。若不能提前完成资金准备，很可能错失最关键的入场时机！

因此，我郑重提醒每一位朋友：
请务必在今天就完成资金筹备，把握感恩节盈利计划，抢占节后的财富先机，为参与 Athena 正式上市与区域代理人计划铺好道路！"""

openai_client = OpenAI(api_key="")
MODEL_NAME = os.getenv("OPENAI_MODEL_NAME", "ft:gpt-4.1-2025-04-14:personal:crypto-translation-20251124:CfN2COPU")


paragraphs = text.split("\n")
output_paragraphs = []

for sentence in paragraphs:
    # If the line is empty, keep it empty
    if sentence.strip() == "":
        output_paragraphs.append("")
        continue

    resp = openai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "Use the translation style you've been trained for."},
            {"role": "user", "content": sentence},
        ],
        temperature=0,
    )

    translated = (resp.choices[0].message.content or "").strip()

    # Clean unwanted patterns
    if ", and" in translated:
        translated = translated.replace(", and", " and")

    if translated.startswith("·"):
        print("Found unwanted leading bullet point, cleaning it.")
        translated = "· " + translated.lstrip("·").strip()

    output_paragraphs.append(translated)

# Join back into one final text
final_text = "\n".join(output_paragraphs)
print(final_text)
