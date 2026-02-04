import asyncio
import json
import os
import time
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from pydantic import Field, PrivateAttr

from app.agent.react import ReActAgent
from app.config import config
from app.exceptions import TokenLimitExceeded
from app.llm import LLM, MULTIMODAL_MODELS
from app.logger import logger
from app.prompt.toolcall import (
    COMPACTION_SYSTEM_PROMPT,
    COMPACTION_USER_PROMPT,
    NEXT_STEP_PROMPT,
    SYSTEM_PROMPT,
)
from app.schema import TOOL_CHOICE_TYPE, AgentState, Message, ToolCall, ToolChoice
from app.tool import CreateChatCompletion, Terminate, ToolCollection

TOOL_CALL_REQUIRED = "Tool calls required but none provided"


class ToolCallAgent(ReActAgent):
    """Base agent class for handling tool/function calls with enhanced abstraction"""

    name: str = "toolcall"
    description: str = "an agent that can execute tool calls."

    system_prompt: str = SYSTEM_PROMPT
    next_step_prompt: str = NEXT_STEP_PROMPT

    available_tools: ToolCollection = ToolCollection(
        CreateChatCompletion(), Terminate()
    )
    tool_choices: TOOL_CHOICE_TYPE = ToolChoice.AUTO  # type: ignore
    special_tool_names: List[str] = Field(default_factory=lambda: [Terminate().name])

    tool_calls: List[ToolCall] = Field(default_factory=list)
    _current_base64_image: Optional[str] = PrivateAttr(default=None)
    _current_on_token: Optional[Callable[[str], None]] = PrivateAttr(default=None)
    _last_compaction_step: int = PrivateAttr(default=0)
    _compaction_in_progress: bool = PrivateAttr(default=False)
    _persistent_memory_loaded: bool = PrivateAttr(default=False)
    max_tools_per_step: int = 1
    max_tool_repeats: int = 5
    _repeat_tool_name: Optional[str] = PrivateAttr(default=None)
    _repeat_tool_signature: Optional[str] = PrivateAttr(default=None)
    _repeat_step: Optional[int] = PrivateAttr(default=None)
    _repeat_count: int = PrivateAttr(default=0)
    _tool_call_counts: Dict[Tuple[int, str], int] = PrivateAttr(default_factory=dict)

    async def think(self, on_token: Optional[Callable[[str], None]] = None) -> bool:
        """Process current state and decide next actions using tools"""
        await self._maybe_compact()
        self._current_on_token = on_token
        if self.next_step_prompt:
            user_msg = Message.user_message(self.next_step_prompt)
            self.messages += [user_msg]

        try:
            # Get response with tool options
            response = await self.llm.ask_tool(
                messages=self.messages,
                system_msgs=(
                    [Message.system_message(self.system_prompt)]
                    if self.system_prompt
                    else None
                ),
                tools=self.available_tools.to_params(),
                tool_choice=self.tool_choices,
                on_token=on_token,
            )
        except ValueError:
            raise
        except Exception as e:
            # Check if this is a RetryError containing TokenLimitExceeded
            if hasattr(e, "__cause__") and isinstance(e.__cause__, TokenLimitExceeded):
                token_limit_error = e.__cause__
                logger.error(
                    f"🚨 Token limit error (from RetryError): {token_limit_error}"
                )
                self.memory.add_message(
                    Message.assistant_message(
                        f"Maximum token limit reached, cannot continue execution: {str(token_limit_error)}"
                    )
                )
                self.state = AgentState.FINISHED
                return False
            raise

        self.tool_calls = tool_calls = (
            response.tool_calls if response and response.tool_calls else []
        )
        content = response.content if response and response.content else ""

        # Log response info
        logger.info(f"✨ {self.name}'s thoughts: {content}")
        logger.info(
            f"🛠️ {self.name} selected {len(tool_calls) if tool_calls else 0} tools to use"
        )
        if tool_calls:
            logger.info(
                f"🧰 Tools being prepared: {[call.function.name for call in tool_calls]}"
            )
            logger.info(f"🔧 Tool arguments: {tool_calls[0].function.arguments}")

        try:
            if response is None:
                raise RuntimeError("No response received from the LLM")

            # Handle different tool_choices modes
            if self.tool_choices == ToolChoice.NONE:
                if tool_calls:
                    logger.warning(
                        f"🤔 Hmm, {self.name} tried to use tools when they weren't available!"
                    )
                if content:
                    self.memory.add_message(Message.assistant_message(content))
                    return True
                return False

            if self.tool_calls and self.max_tools_per_step > 0:
                self.tool_calls = self.tool_calls[: self.max_tools_per_step]
                tool_calls = self.tool_calls

            # Create and add assistant message
            assistant_msg = (
                Message.from_tool_calls(content=content, tool_calls=self.tool_calls)
                if self.tool_calls
                else Message.assistant_message(content)
            )
            self.memory.add_message(assistant_msg)

            if self.tool_choices == ToolChoice.REQUIRED and not self.tool_calls:
                return True  # Will be handled in act()

            # For 'auto' mode, continue with content if no commands but content exists
            if self.tool_choices == ToolChoice.AUTO and not self.tool_calls:
                logger.info(f"[THINK] AUTO mode, no tool_calls. content length={len(content)}, content={content[:100]}...")
                return bool(content)

            logger.info(f"[THINK] Has tool_calls={bool(self.tool_calls)}, count={len(self.tool_calls) if self.tool_calls else 0}")
            return bool(self.tool_calls)
        except Exception as e:
            logger.error(f"🚨 Oops! The {self.name}'s thinking process hit a snag: {e}")
            self.memory.add_message(
                Message.assistant_message(
                    f"Error encountered while processing: {str(e)}"
                )
            )
            return False

    async def _maybe_compact(self) -> None:
        compaction = config.compaction
        if not compaction or not compaction.auto:
            return
        self._load_persistent_memory(compaction)
        if self._compaction_in_progress:
            return
        if (self.current_step - self._last_compaction_step) < compaction.cooldown_steps:
            return
        messages = self.memory.messages
        if len(messages) < compaction.min_messages_to_compact:
            return
        supports_images = self.llm.model in MULTIMODAL_MODELS
        try:
            formatted = LLM.format_messages(messages, supports_images)
        except Exception:
            return
        total_tokens = self.llm.count_message_tokens(formatted)
        limit = compaction.max_input_tokens or self.llm.max_input_tokens or 32000
        usable = max(
            0,
            int(limit * compaction.token_threshold_ratio)
            - compaction.output_reserve_tokens,
        )
        if total_tokens <= usable:
            return
        keep_n = max(2, compaction.retain_last_messages)
        if len(messages) <= keep_n:
            return
        pinned_messages = self._extract_pinned_messages(messages, compaction)
        to_summarize = [
            msg
            for msg in messages[:-keep_n]
            if not self._is_pinned(msg, pinned_messages)
        ]
        pinned_context = self._render_pinned_context(pinned_messages, compaction)
        plan_snapshot = self._read_plan_snapshot(compaction)
        summary_input = self._build_summary_input(
            pinned_context, plan_snapshot, to_summarize
        )
        if not summary_input.strip():
            return
        self._compaction_in_progress = True
        try:
            summary = await self.llm.ask(
                messages=[
                    Message.user_message(
                        COMPACTION_USER_PROMPT.format(conversation=summary_input)
                    )
                ],
                system_msgs=[Message.system_message(COMPACTION_SYSTEM_PROMPT)],
                stream=False,
                temperature=0.0,
                max_tokens=compaction.max_summary_tokens,
            )
        finally:
            self._compaction_in_progress = False
        if not summary:
            return
        summary_message = Message.system_message(
            f"{compaction.summary_prefix}\n{summary}".strip()
        )
        recent_messages = [
            msg
            for msg in messages[-keep_n:]
            if not self._is_pinned(msg, pinned_messages)
        ]
        self.memory.messages = pinned_messages + [summary_message] + recent_messages
        self._last_compaction_step = self.current_step
        self._append_persistent_summary(compaction, summary)

    def _extract_pinned_messages(
        self, messages: List[Message], compaction
    ) -> List[Message]:
        if not compaction.retain_system_messages:
            return []
        pinned: List[Message] = []
        keywords = [k.lower() for k in compaction.rule_keywords or []]
        for msg in messages:
            if msg.role != "system":
                continue
            content = msg.content or ""
            if compaction.summary_prefix and content.startswith(
                compaction.summary_prefix
            ):
                continue
            if not keywords:
                pinned.append(msg)
                continue
            content_lower = content.lower()
            if any(k in content_lower for k in keywords):
                pinned.append(msg)
        if (
            compaction.max_pinned_messages
            and len(pinned) > compaction.max_pinned_messages
        ):
            pinned = pinned[-compaction.max_pinned_messages :]
        return self._dedupe_messages(pinned)

    def _dedupe_messages(self, messages: List[Message]) -> List[Message]:
        seen = set()
        deduped: List[Message] = []
        for msg in messages:
            key = (
                msg.role,
                msg.content or "",
                msg.name or "",
                msg.tool_call_id or "",
            )
            if key in seen:
                continue
            seen.add(key)
            deduped.append(msg)
        return deduped

    def _is_pinned(self, msg: Message, pinned: List[Message]) -> bool:
        for pinned_msg in pinned:
            if (
                pinned_msg.role == msg.role
                and (pinned_msg.content or "") == (msg.content or "")
                and (pinned_msg.name or "") == (msg.name or "")
                and (pinned_msg.tool_call_id or "") == (msg.tool_call_id or "")
            ):
                return True
        return False

    def _render_pinned_context(self, messages: List[Message], compaction) -> str:
        if not messages:
            return ""
        lines = []
        for msg in messages:
            content = (msg.content or "").strip()
            if not content:
                continue
            lines.append(content)
        if not lines:
            return ""
        text = "\n".join(lines)
        return f"Pinned Rules:\n{text}"

    def _read_plan_snapshot(self, compaction) -> str:
        if not compaction.include_plan_snapshot:
            return ""
        plan_path = os.path.join(os.getcwd(), compaction.plan_filename)
        if not os.path.exists(plan_path):
            return ""
        try:
            with open(plan_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception:
            return ""
        if compaction.plan_max_chars and len(content) > compaction.plan_max_chars:
            content = content[: compaction.plan_max_chars]
        content = content.strip()
        if not content:
            return ""
        return f"Plan Snapshot:\n{content}"

    def _load_persistent_memory(self, compaction) -> None:
        if self._persistent_memory_loaded:
            return
        self._persistent_memory_loaded = True
        if not compaction.include_persisted_memory:
            return
        path = os.path.join(os.getcwd(), compaction.memory_filename)
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = f.read().splitlines()
        except Exception:
            return
        if not lines:
            return
        summaries = []
        for line in lines[-compaction.max_persisted_summaries :]:
            try:
                item = json.loads(line)
            except Exception:
                continue
            summary = (item.get("summary") or "").strip()
            if not summary:
                continue
            summaries.append(summary)
        if not summaries:
            return
        existing = {
            (msg.content or "") for msg in self.memory.messages if msg.role == "system"
        }
        new_messages = []
        for summary in summaries:
            content = f"{compaction.summary_prefix}\n{summary}".strip()
            if content in existing:
                continue
            new_messages.append(Message.system_message(content))
        if new_messages:
            self.memory.messages = new_messages + self.memory.messages

    def _append_persistent_summary(self, compaction, summary: str) -> None:
        if not compaction.persist_summary:
            return
        summary = summary.strip()
        if not summary:
            return
        path = os.path.join(os.getcwd(), compaction.memory_filename)
        payload = {"summary": summary, "ts": int(time.time())}
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        except Exception:
            return

    def _build_summary_input(
        self, pinned_context: str, plan_snapshot: str, to_summarize: List[Message]
    ) -> str:
        parts = []
        if pinned_context:
            parts.append(pinned_context)
        if plan_snapshot:
            parts.append(plan_snapshot)
        parts.append(self._render_messages_for_summary(to_summarize))
        return "\n\n".join(part for part in parts if part.strip())

    def _render_messages_for_summary(self, messages: List[Message]) -> str:
        lines: List[str] = []
        for msg in messages:
            role = msg.role
            content = msg.content or ""
            if msg.tool_calls:
                tool_parts = []
                for call in msg.tool_calls:
                    if isinstance(call, dict):
                        function = call.get("function", {})
                        name = function.get("name", "")
                        arguments = function.get("arguments", "")
                    else:
                        name = call.function.name
                        arguments = call.function.arguments
                    tool_parts.append(f"{name}({arguments})")
                tool_calls_text = "; ".join(tool_parts)
                if content:
                    lines.append(f"{role}: {content}")
                lines.append(f"{role} tool_calls: {tool_calls_text}")
                continue
            if msg.tool_call_id or msg.name:
                name = msg.name or ""
                lines.append(f"{role}({name}): {content}")
            else:
                lines.append(f"{role}: {content}")
        return "\n".join(line for line in lines if line.strip())

    async def execute_tool(self, command: ToolCall) -> str:
        """Execute a single tool call with robust error handling and real-time streaming support"""
        if not command or not command.function or not command.function.name:
            return "Error: Invalid command format"

        name = command.function.name
        if name not in self.available_tools.tool_map:
            return f"Error: Unknown tool '{name}'"

        key = (self.current_step, name)
        self._tool_call_counts[key] = self._tool_call_counts.get(key, 0) + 1
        if self._tool_call_counts[key] > self.max_tool_repeats:
            notice = (
                f"Tool '{name}' exceeded retry limit ({self.max_tool_repeats}) in step {self.current_step}. "
                "Execution paused to prevent endless retries. Please change strategy."
            )
            self.memory.add_message(Message.assistant_message(notice))
            self.state = AgentState.FINISHED
            return notice

        args: Dict[str, Any] = {}
        try:
            # Parse arguments
            args = json.loads(command.function.arguments or "{}")

            # Execute the tool
            logger.info(f"🔧 Activating tool: '{name}'...")

            # Pass on_token context to the tool if it's str_replace_editor
            if name == "str_replace_editor" and self._current_on_token:
                tool_instance = self.available_tools.tool_map[name]
                # Set the callback temporarily on the instance
                setattr(tool_instance, "_stream_callback", self._current_on_token)

            result = await self.available_tools.execute(name=name, tool_input=args)

            # Handle special tools
            await self._handle_special_tool(name=name, result=result)

            # Check if result is a ToolResult with base64_image
            if hasattr(result, "base64_image") and result.base64_image:
                self._current_base64_image = result.base64_image

            # Format result for display
            if result:
                observation = f"Observed output of cmd `{name}` executed: {str(result)}"
            else:
                observation = f"Cmd `{name}` completed with no output"

            return observation
        except json.JSONDecodeError:
            error_msg = f"Error parsing arguments for {name}: Invalid JSON format"
            return f"Error: {error_msg}"
        except Exception as e:
            error_msg = f"⚠️ Tool '{name}' encountered a problem: {str(e)}"
            logger.exception(error_msg)
            if name != "read_file":
                path = args.get("path") if isinstance(args, dict) else None
                if (
                    isinstance(path, str)
                    and "read_file" in self.available_tools.tool_map
                ):
                    try:
                        read_result = await self.available_tools.execute(
                            name="read_file", tool_input={"path": path}
                        )
                        error_msg = f"{error_msg}\nRead file output:\n{read_result}"
                    except Exception as read_error:
                        logger.warning(
                            f"Failed to read file after tool error: {read_error}"
                        )
            return f"Error: {error_msg}"

    async def _handle_special_tool(self, name: str, result: Any, **kwargs):
        """Handle special tool execution and state changes"""
        if not self._is_special_tool(name):
            return

        if self._should_finish_execution(name=name, result=result, **kwargs):
            # Set agent state to finished
            logger.info(f"🏁 Special tool '{name}' has completed the task!")
            self.state = AgentState.FINISHED

    @staticmethod
    def _should_finish_execution(**kwargs) -> bool:
        """Determine if tool execution should finish the agent"""
        return True

    def _is_special_tool(self, name: str) -> bool:
        """Check if tool name is in special tools list"""
        return name.lower() in [n.lower() for n in self.special_tool_names]

    async def cleanup(self):
        """Clean up resources used by the agent's tools."""
        logger.info(f"🧹 Cleaning up resources for agent '{self.name}'...")
        for tool_name, tool_instance in self.available_tools.tool_map.items():
            if hasattr(tool_instance, "cleanup") and asyncio.iscoroutinefunction(
                tool_instance.cleanup
            ):
                try:
                    await tool_instance.cleanup()
                except Exception as e:
                    logger.error(f"🚨 Error cleaning up tool '{tool_name}': {e}")
        logger.info(f"✨ Cleanup complete for agent '{self.name}'.")

    async def run(
        self,
        request: Optional[str] = None,
        on_token: Optional[Callable[[str], None]] = None,
    ) -> str:
        """Run the agent with cleanup when done."""
        try:
            return await super().run(request, on_token=on_token)
        finally:
            await self.cleanup()

    async def act(self) -> str:
        """Execute tool calls and handle their results"""
        if not self.tool_calls:
            if self.tool_choices == ToolChoice.REQUIRED:
                raise ValueError(TOOL_CALL_REQUIRED)
            return self.memory.messages[-1].content or "No content"

        results = []
        for command in self.tool_calls[: self.max_tools_per_step]:
            self._current_base64_image = None
            result = await self.execute_tool(command)

            # Use a safe way to check max_observe
            max_obs = getattr(self, "max_observe", None)
            if max_obs and len(str(result)) > max_obs:
                result = str(result)[:max_obs]

            tool_msg = Message.tool_message(
                content=str(result),
                tool_call_id=command.id,
                name=command.function.name,
                base64_image=self._current_base64_image,
            )
            self.memory.add_message(tool_msg)
            results.append(str(result))

            tool_name = command.function.name
            signature = str(result).strip()
            if (
                self._repeat_tool_name == tool_name
                and self._repeat_tool_signature == signature
                and self._repeat_step == self.current_step
            ):
                self._repeat_count += 1
            else:
                self._repeat_tool_name = tool_name
                self._repeat_tool_signature = signature
                self._repeat_step = self.current_step
                self._repeat_count = 1

            if self._repeat_count >= self.max_tool_repeats:
                notice = (
                    f"Tool '{tool_name}' returned similar results {self._repeat_count} times in the same step. "
                    "Execution paused to prevent endless retries. Please change strategy."
                )
                self.memory.add_message(Message.assistant_message(notice))
                self.state = AgentState.FINISHED
                return notice

        return "\n\n".join(results)
