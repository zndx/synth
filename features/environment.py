"""Behave environment — tier tags (house standard):

@tier-0  fast, hermetic (default)
@tier-1  needs devenv services; opt in with SYNTH_BDD_TIER1=1
@slow    long-running
"""
import os


def before_scenario(context, scenario):
    if "tier-1" in scenario.effective_tags and not os.environ.get("SYNTH_BDD_TIER1"):
        scenario.skip("tier-1 needs devenv services — set SYNTH_BDD_TIER1=1")
