import fnmatch
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import config
from app.tool.base import BaseTool, ToolResult


def _resolve_skill_dirs() -> List[Path]:
    skills_config = config.skills_config
    raw_dirs = skills_config.directories if skills_config else []
    if not raw_dirs:
        raw_dirs = [
            ".opencode/skills",
            str(Path.home() / ".config" / "opencode" / "skills"),
        ]
    resolved = []
    for raw in raw_dirs:
        if not raw:
            continue
        path = Path(raw).expanduser()
        if not path.is_absolute():
            path = config.root_path / path
        resolved.append(path)
    return resolved


def _extract_summary(content: str) -> str:
    lines = [line.strip() for line in content.splitlines()]
    for line in lines:
        if not line:
            continue
        if line.startswith("#"):
            continue
        return line[:200]
    return lines[0][:200] if lines else ""


def _discover_skills() -> Dict[str, Dict[str, Any]]:
    skills: Dict[str, Dict[str, Any]] = {}
    for base_dir in _resolve_skill_dirs():
        if not base_dir.exists():
            continue
        for entry in base_dir.iterdir():
            if not entry.is_dir():
                continue
            skill_file = entry / "SKILL.md"
            if not skill_file.exists():
                continue
            name = entry.name
            if name in skills:
                continue
            try:
                content = skill_file.read_text(encoding="utf-8")
            except Exception:
                content = ""
            skills[name] = {
                "name": name,
                "dir": str(entry),
                "path": str(skill_file),
                "summary": _extract_summary(content),
            }
    return skills


def _matches(patterns: List[str], target: str) -> bool:
    return any(fnmatch.fnmatch(target, pattern) for pattern in patterns if pattern)


def _check_permission(name: str, path: str) -> str:
    skills_config = config.skills_config
    if skills_config and not skills_config.enabled:
        return "disabled"
    allow = skills_config.allow if skills_config else ["*"]
    deny = skills_config.deny if skills_config else []
    ask = skills_config.ask if skills_config else []
    targets = [name, path]
    if any(_matches(deny, target) for target in targets):
        return "deny"
    if any(_matches(ask, target) for target in targets):
        return "ask"
    if not allow:
        return "allow"
    if any(_matches(allow, target) for target in targets):
        return "allow"
    return "deny"


class SkillFindTool(BaseTool):
    name: str = "skill_find"
    description: str = "List available agent skills"
    parameters: Optional[dict] = {
        "type": "object",
        "properties": {},
    }

    async def execute(self, **kwargs) -> ToolResult:
        skills = _discover_skills()
        items = []
        for item in skills.values():
            permission = _check_permission(item["name"], item["path"])
            items.append(
                {
                    "name": item["name"],
                    "summary": item["summary"],
                    "dir": item["dir"],
                    "permission": permission,
                }
            )
        items.sort(key=lambda x: x["name"])
        return self.success_response({"skills": items, "total": len(items)})


class SkillUseTool(BaseTool):
    name: str = "skill_use"
    description: str = "Load a skill by name and return its instructions"
    parameters: Optional[dict] = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "include_resources": {"type": "boolean"},
        },
        "required": ["name"],
    }

    async def execute(self, **kwargs) -> ToolResult:
        name = (kwargs.get("name") or "").strip()
        include_resources = bool(kwargs.get("include_resources"))
        if not name:
            return self.fail_response("Missing skill name")
        skills = _discover_skills()
        skill = skills.get(name)
        if not skill:
            return self.fail_response(f"Skill '{name}' not found")
        permission = _check_permission(skill["name"], skill["path"])
        if permission in {"deny", "ask", "disabled"}:
            return self.fail_response(f"Skill '{name}' is not permitted: {permission}")
        try:
            content = Path(skill["path"]).read_text(encoding="utf-8")
        except Exception as e:
            return self.fail_response(f"Failed to read skill: {e}")
        payload: Dict[str, Any] = {
            "name": skill["name"],
            "content": content,
            "dir": skill["dir"],
        }
        if include_resources:
            resources = []
            try:
                for entry in Path(skill["dir"]).iterdir():
                    if entry.name == "SKILL.md":
                        continue
                    if entry.is_file():
                        resources.append(entry.name)
            except Exception:
                resources = []
            payload["resources"] = sorted(resources)
        return self.success_response(payload)


class SkillResourceTool(BaseTool):
    name: str = "skill_resource"
    description: str = "Read a resource file inside a skill directory"
    parameters: Optional[dict] = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "path": {"type": "string"},
        },
        "required": ["name", "path"],
    }

    async def execute(self, **kwargs) -> ToolResult:
        name = (kwargs.get("name") or "").strip()
        resource_path = (kwargs.get("path") or "").strip()
        if not name or not resource_path:
            return self.fail_response("Missing skill name or resource path")
        skills = _discover_skills()
        skill = skills.get(name)
        if not skill:
            return self.fail_response(f"Skill '{name}' not found")
        permission = _check_permission(skill["name"], skill["path"])
        if permission in {"deny", "ask", "disabled"}:
            return self.fail_response(f"Skill '{name}' is not permitted: {permission}")
        base_dir = Path(skill["dir"]).resolve()
        target = (base_dir / resource_path).resolve()
        if base_dir not in target.parents and target != base_dir:
            return self.fail_response("资源路径超出技能目录")
        if not target.exists() or not target.is_file():
            return self.fail_response("Resource not found")
        try:
            content = target.read_text(encoding="utf-8")
        except Exception as e:
            return self.fail_response(f"Failed to read resource: {e}")
        return self.success_response(
            {"name": name, "path": str(target), "content": content}
        )
