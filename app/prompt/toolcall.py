SYSTEM_PROMPT = "You are an agent that can execute tool calls"

COMPACTION_SYSTEM_PROMPT = (
    "You are summarizing a conversation for continuation by another agent. "
    "Produce a compact, structured handoff that preserves critical context."
)

COMPACTION_USER_PROMPT = (
    "Summarize the conversation below for continuation. "
    "Use these sections with short, dense bullets:\n"
    "1) Primary Goal\n"
    "2) Current Status\n"
    "3) Files Touched (paths only)\n"
    "4) Key Decisions\n"
    "5) Errors and Fixes\n"
    "6) Rules and Constraints\n"
    "7) Next Steps\n\n"
    "Pinned context and plan snapshot may appear before the conversation. "
    "Preserve them in Rules and Current Status.\n\n"
    "Conversation:\n{conversation}"
)

NEXT_STEP_PROMPT = (
    "If you want to stop interaction, use `terminate` tool/function call."
)
