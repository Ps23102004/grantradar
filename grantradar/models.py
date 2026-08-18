"""Shared records returned by GrantRadar data sources."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Opportunity:
    id: str
    title: str
    agency: str
    open_date: str
    close_date: str
    status: str
    source: str


@dataclass
class AwardRecord:
    award_id: str
    agency: str
    fiscal_year: int
    amount: float
    pi_name: str
    org_name: str
    title: str
    source: str


@dataclass
class MatchResult:
    opportunity: Opportunity
    score_note: str
