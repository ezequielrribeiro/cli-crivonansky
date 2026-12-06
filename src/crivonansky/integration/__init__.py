"""Integração do Crivonansky com agentes de código."""

from crivonansky.integration.agents import Agent, get_agent, registry, resolve_agents
from crivonansky.integration.skills import (
    install_skill,
    installed_agents,
    list_skills,
    remove_skill,
    skill_source,
)

__all__ = [
    "Agent",
    "get_agent",
    "install_skill",
    "installed_agents",
    "list_skills",
    "registry",
    "remove_skill",
    "resolve_agents",
    "skill_source",
]
