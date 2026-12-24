from llm import ask_text
 
SYSTEM_PROMPT = """You are a senior business analyst revising an SRS document.
You get the current SRS and the change instructions from the user.
Rules:
- Apply every instruction. If one change affects other sections, update those too.
- Keep everything else exactly as it is, including FR and NFR numbers.
- Give new requirements the next free number.
- Each FR must describe exactly ONE capability and have acceptance criteria.
Return ONLY the full updated SRS in Markdown, without code fences."""
 
 
def revise(srs: str, instructions: str) -> str:
    user_input = f"CURRENT SRS:\n{srs}\n\nCHANGE INSTRUCTIONS:\n{instructions}"
    return ask_text(SYSTEM_PROMPT, user_input)
 