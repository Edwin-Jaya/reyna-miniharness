from miniharness.agent.prompts import PROMPTS, SYSTEM_PROMPT

def test_prompt_variants_extend_baseline():
    assert PROMPTS["baseline"] == SYSTEM_PROMPT
    assert len(set(PROMPTS.values())) == len(PROMPTS)
    for name, text in PROMPTS.items():
        assert text.startswith(SYSTEM_PROMPT), name
    