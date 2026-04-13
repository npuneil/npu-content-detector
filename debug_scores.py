"""Compare old vs new analyzer scores side by side."""
from app.analyzer import NPUContentAnalyzer as OldAnalyzer
from app.analyzer_v2 import NPUContentAnalyzer as NewAnalyzer

old = OldAnalyzer()
new = NewAnalyzer()

ai_text = (
    "The concept of artificial intelligence has undergone a remarkable transformation "
    "in recent decades, evolving from a theoretical curiosity into a practical tool "
    "that permeates virtually every aspect of modern life. From healthcare diagnostics "
    "to autonomous vehicles, AI systems are increasingly demonstrating capabilities "
    "that were once thought to be exclusively within the domain of human cognition. "
    "This paradigm shift raises profound questions about the nature of intelligence "
    "itself, the ethical implications of delegating decision-making to algorithmic "
    "systems, and the socioeconomic consequences of widespread automation. As we stand "
    "at the precipice of this technological revolution, it becomes imperative to examine "
    "both the tremendous potential benefits and the significant challenges that artificial "
    "intelligence presents to society as a whole."
)

r_old = old.analyze_text(ai_text)
r_new = new.analyze_text(ai_text)

print("=== OLD Analyzer (AI text) ===")
print(f"  Overall: {r_old['score']}  verdict: {r_old['verdict']}")
for k, v in r_old["factors"].items():
    if isinstance(v, dict) and "score" in v:
        print(f"  {k}: {v['score']}")

print()
print("=== NEW Analyzer (AI text) ===")
print(f"  Overall: {r_new['score']}  verdict: {r_new['verdict']}")
for k, v in r_new["factors"].items():
    if isinstance(v, dict) and "score" in v:
        print(f"  {k}: {v['score']}")

# Also compare real text
real_text = (
    "Hey Sarah - just wanted to follow up on our conversation from last week. "
    "I talked to Dave in procurement and he said the Q3 budget is basically locked "
    "at this point, but he might be able to shuffle some money around from the "
    "training line item if we can justify it as professional development."
)

r_old2 = old.analyze_text(real_text)
r_new2 = new.analyze_text(real_text)
print()
print("=== OLD Analyzer (Real text) ===")
print(f"  Overall: {r_old2['score']}  verdict: {r_old2['verdict']}")
print()
print("=== NEW Analyzer (Real text) ===")
print(f"  Overall: {r_new2['score']}  verdict: {r_new2['verdict']}")
