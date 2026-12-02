from pathlib import Path


ORIGINAL = (Path(__file__).resolve().parents[2] /
            "prompts/reflection_candidates/b_original_instruction.txt").read_text(encoding="utf-8").strip()
PLAN_CUE = "\n\nNew plan:"


def reflection_prompt(query, scenario, memory, instruction, *, position="prefix"):
    """Keep upstream examples, scenario, memory and final cue byte-for-byte."""
    original_query = query(scenario, memory)
    if instruction is None:
        return original_query
    if not original_query.startswith(ORIGINAL + " Here are two examples:"):
        raise ValueError("Unexpected upstream reflection instruction prefix")
    instruction = instruction.strip()
    if not instruction:
        raise ValueError("Reflection instruction must not be empty")
    suffix = original_query[len(ORIGINAL):]
    if position == "prefix":
        return instruction + suffix
    if position != "before-plan":
        raise ValueError(f"Unknown reflection instruction position: {position}")
    if not suffix.endswith(PLAN_CUE):
        raise ValueError("Unexpected upstream reflection plan cue")
    # Swap the instruction and core, retaining their original one-space separator.
    core = suffix[1:-len(PLAN_CUE)]
    return core + " " + instruction + PLAN_CUE
