import json
from extractor_agent import extract
from clarifier_agent import clarify
from srs_writer_agent import write_srs
from reviewer_agent import review 
from competitor_agent import analyze

# 1. Transcript eka kiyawanna
with open("sample_transcript.txt", encoding="utf-8") as f:
    transcript = f.read()

# 2. Extract + clarify
reqs = extract(transcript)
with open("competitors.txt", encoding="utf-8") as f:
    comp = analyze(reqs, f.read())
print("\n🏆 Gaps vs competitors:")
for g in comp["must_have_gaps"]:
    print(f"   - {g['feature']} ({g['seen_in']})")
questions = clarify({"transcript": transcript, "requirements": reqs,
                     "competitor_gaps": comp["must_have_gaps"]})["questions"]

# 3. Questions ahala answers ganna
answers = []
for i, q in enumerate(questions, 1):
    print(f"\n{i}. {q['question']}")
    for n, a in enumerate(q["suggested_answers"], 1):
        print(f"   {n}) {a}")
    reply = input("Answer (number or type your own): ").strip()
    if not reply:
        reply = "Not decided yet"
    if reply.isdigit() and 1 <= int(reply) <= len(q["suggested_answers"]):
        reply = q["suggested_answers"][int(reply) - 1]
    answers.append(f"Q: {q['question']}\nA: {reply}")

# 4. Answers transcript ekata ekathu karala aye extract
full_text = transcript + "\n\nClarifications:\n" + "\n\n".join(answers)
final_reqs = extract(full_text)
print("\n=== FINAL REQUIREMENTS ===")
print(json.dumps(final_reqs, indent=2))
srs = write_srs(final_reqs)
for round_no in range(1, 4):          # max 3 reviews
    result = review(srs)
    print(f"\n🔍 Review round {round_no}: score {result['score']}/10")
    for issue in result["issues"]:
        print(f"   - [{issue['section']}] {issue['problem']}")
    if result["score"] >= 8 or round_no == 3:
        break
    print("✍️  Rewriting with feedback...")
    srs = write_srs(final_reqs, result["issues"])

with open("SRS.md", "w", encoding="utf-8") as f:
    f.write(srs)
print("\n✅ SRS saved to SRS.md")