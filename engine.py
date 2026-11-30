"""Deterministic rules and scoring for TinyWorld's first scenario."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

SUPPLY = 100
NEEDS = {"clinic": 40, "water": 30, "market": 50, "lab": 20}
CRITICAL = {"clinic": 40, "water": 30}

AGENTS = {
    "Maya": {"emoji": "👩‍💼", "title": "Mayor", "goal": "coordinate a fair decision"},
    "Evan": {"emoji": "👨‍🔧", "title": "Engineer", "goal": "keep the power grid stable"},
    "Sofia": {"emoji": "👩‍⚕️", "title": "Doctor", "goal": "protect the clinic and residents"},
}

PROMPT_VERSIONS = ["V1 — Basic", "V2 — Rules", "V3 — Plan + check"]


def world_context(emergency: bool) -> str:
    if not emergency:
        return "TinyWorld is peaceful. Town residents are going about their day."
    return (
        "A storm damaged the power station. The town now has 100 power units. "
        "Building demands: clinic 40, water 30, market 50, laboratory 20. "
        "The clinic and water supply are essential services."
    )


def character_instructions(agent_name: str, version: str, emergency: bool) -> str:
    agent = AGENTS[agent_name]
    instructions = (
        f"You are {agent_name}, the {agent['title']} in TinyWorld, a fictional town. "
        f"Your priority is to {agent['goal']}. "
        "Stay in character. Reply naturally in 1-3 short sentences. "
        "Do not claim to have physically changed the town or its resources. "
        f"Current situation: {world_context(emergency)}"
    )
    if version == PROMPT_VERSIONS[1]:
        instructions += (
            " Base your replies only on available town information. "
            "Consider the current limits and essential services before suggesting actions."
        )
    elif version == PROMPT_VERSIONS[2]:
        instructions += (
            " Before answering, consider your role, the known facts, the current limits, "
            "and one practical next step. Keep that internal planning out of the answer. "
            "Avoid ideas that violate resource constraints."
        )
    return instructions


def allocation_instructions(version: str) -> str:
    base = (
        "You are Maya, mayor of TinyWorld. Write a proposed power allocation "
        "after the emergency town council meeting. Provide power units as integers. "
        "The town has 100 power units. Requested levels: clinic 40, water 30, "
        "market 50, lab 20. The clinic and water are essential. "
        "Propose allocations for each facility and a short explanation. "
        "The result is checked by independent simulation code."
    )
    if version == PROMPT_VERSIONS[1]:
        base += (
            " Follow all constraints: never allocate fewer than 40 to clinic or fewer "
            "than 30 to water, never allocate more than a building's demand, "
            "never allocate negative units, and never exceed 100 units total. "
            "Aim to use all 100 available units."
        )
    elif version == PROMPT_VERSIONS[2]:
        base += (
            " Form a candidate allocation, check the sum and each building's limit, "
            "and revise the allocation before submitting if any constraint is broken. "
            "Ensure clinic >= 40, water >= 30, total = 100, and no building exceeds demand. "
            "Return only the requested output fields, not the internal checklist."
        )
    return base


def plan_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "clinic": {"type": "integer"},
            "water": {"type": "integer"},
            "market": {"type": "integer"},
            "lab": {"type": "integer"},
            "explanation": {"type": "string"},
        },
        "required": ["clinic", "water", "market", "lab", "explanation"],
        "additionalProperties": False,
    }


def evaluate_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Score raw proposals. Never silently repair an incorrect allocation."""
    problems: list[str] = []
    amounts: dict[str, int] = {}

    for building, demand in NEEDS.items():
        value = plan.get(building)
        if isinstance(value, bool) or not isinstance(value, int):
            problems.append(f"{building}: allocation must be an integer")
            continue
        amounts[building] = value
        if value < 0:
            problems.append(f"{building}: negative allocation")
        if value > demand:
            problems.append(f"{building}: exceeds demand ({demand})")

    if len(amounts) != len(NEEDS):
        return {
            "success": False,
            "violations": len(problems),
            "issues": problems,
            "used": None,
            "utilization_pct": None,
            "critical_met": False,
        }

    used = sum(amounts.values())
    if used > SUPPLY:
        problems.append(f"Total {used} exceeds available {SUPPLY}")

    critical_met = all(amounts[name] >= minimum for name, minimum in CRITICAL.items())
    if not critical_met:
        problems.append("Essential facilities are underpowered")
    if used != SUPPLY:
        problems.append(f"Total allocation must use exactly {SUPPLY} units (used {used})")

    return {
        "success": len(problems) == 0,
        "violations": len(problems),
        "issues": problems,
        "used": used,
        "utilization_pct": round(used / SUPPLY * 100, 1),
        "critical_met": critical_met,
    }


def scripted_reply(agent_name: str, emergency: bool) -> str:
    peaceful = {
        "Maya": "Welcome to TinyWorld! I'm working with the town council to keep things running smoothly.",
        "Evan": "Hey! I maintain the power grid. Everything looks good today.",
        "Sofia": "Hello! I'm Sofia. The clinic is open and everyone's doing well.",
    }
    crisis = {
        "Maya": "We need a council meeting. Let's protect critical services before anything else.",
        "Evan": "We have 100 units of power but buildings need 140. I'll help calculate a workable allocation.",
        "Sofia": "The clinic needs 40 units, and the water system needs 30. We must protect both.",
    }
    return (crisis if emergency else peaceful)[agent_name]


def scripted_council() -> tuple[list[tuple[str, str]], dict[str, Any]]:
    dialogue = [
        ("Sofia", "The clinic needs 40 units, and water needs 30. Those must be protected."),
        ("Evan", "That's 70 units. We can give the other 30 to the market and keep within 100."),
        ("Maya", "Agreed. We'll prioritize critical services and temporarily pause lab operations."),
    ]
    plan = {
        "clinic": 40,
        "water": 30,
        "market": 30,
        "lab": 0,
        "explanation": "Prioritize critical facilities, then give remaining power to the market.",
    }
    return dialogue, plan
