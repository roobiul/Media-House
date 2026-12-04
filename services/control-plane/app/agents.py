"""Specialist AI Agents for Robiul AI Studio (Phase 3)."""

import json
import re
from typing import Any

from .llm_gateway import call_free_llm


def _parse_json_response(raw: str) -> dict[str, Any]:
    """Extract and parse JSON from an LLM response, stripping markdown fences if present."""
    cleaned = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    return json.loads(cleaned)


async def run_research_agent(niche_hint: str = "small business mistakes & digital awareness in Bangladesh") -> dict[str, Any]:
    """Agent 2: Discover & rank 3 realistic, educational Bangladeshi short-video topics."""
    system_prompt = (
        "You are the Research & Trend Agent for Robiul AI Studio, a Bangladeshi educational 3D media house. "
        "Propose 3 high-potential 60-second vertical video topics featuring recurring characters "
        "Rahim Kaka (small shopkeeper who makes common mistakes), Karim Kaka (wise elder advisor), "
        "and Suman (tech-aware young helper) in a Bangladeshi village. "
        "RULES: Never invent fake statistics, fake survey percentages, or fake URLs. "
        "Return ONLY valid JSON with key 'topics' (list of 3 objects with keys: "
        "'title_bn', 'title_en', 'category', 'audience_hook', 'educational_lesson', 'trend_score')."
    )
    user_prompt = f"Niche focus: {niche_hint}. Generate 3 ranked topic ideas."
    raw = await call_free_llm("smart-writer", system_prompt, user_prompt, agent_name="research_agent", temperature=0.6)
    return _parse_json_response(raw)


async def run_bengali_scriptwriter_agent(title_bn: str, educational_lesson: str) -> str:
    """Agent 3: Write a natural Bangladeshi Bengali 60-second vertical short script."""
    system_prompt = (
        "You are the Bengali Scriptwriter Agent for Robiul AI Studio. "
        "Write natural, everyday Bangladeshi Bengali (চলতি বাংলা, আঞ্চলিকতা-ঘেঁষা স্বাভাবিক সংলাপ) — "
        "NEVER robotic, literal-translated, or overly bookish Bengali. "
        "Target format: 60-second Vertical Short (9:16), ~120-140 spoken words total.\n"
        "Characters:\n"
        "- রহিম কাকা: গ্রামের ছোট দোকানদার, মাঝে মাঝে তাড়াহুড়ো করে ভুল সিদ্ধান্ত নেন।\n"
        "- করিম কাকা: অভিজ্ঞ ব্যবসায়ী, শান্তভাবে ভালো পরামর্শ দেন।\n"
        "- সুমন: তরুণ টেক-সচেতন ছেলে, সহজভাবে ডিজিটাল সমাধান দেখায়।\n"
        "Structure: [0-3s Hook] -> [Conflict/Mistake] -> [Advice/Solution] -> [Ending Punchline/CTA]."
    )
    user_prompt = (
        f"Topic: {title_bn}\n"
        f"Core Lesson: {educational_lesson}\n"
        "Write the complete 60-second script with clear character names and brief scene cues."
    )
    return await call_free_llm(
        "bengali-scriptwriter", system_prompt, user_prompt, agent_name="bengali_scriptwriter", temperature=0.75
    )


async def run_director_storyboard_agent(bengali_script: str) -> dict[str, Any]:
    """Agent 4: Convert Bengali script into a shot-by-shot JSON storyboard for 9:16 production."""
    system_prompt = (
        "You are the Director & Storyboard Agent for Robiul AI Studio. "
        "Convert the given 60-second Bengali script into 5 to 7 concise shots for a 9:16 Vertical Short. "
        "Visual style: Cinematic stylized 3D animation (Pixar-like), consistent Bangladeshi village market, warm natural lighting. "
        "Return ONLY valid JSON with key 'scenes' (list of objects with keys: "
        "'scene_number' (int), 'duration_sec' (int), 'characters' (list of strings), "
        "'camera_angle' (string), 'action' (string), 'bengali_dialogue' (string), "
        "'visual_prompt' (detailed English prompt for ComfyUI SD 1.5 / Blender))."
    )
    user_prompt = f"Script:\n{bengali_script}"
    raw = await call_free_llm("smart-writer", system_prompt, user_prompt, agent_name="director_storyboard", temperature=0.5)
    return _parse_json_response(raw)


async def run_seo_growth_agent(title_bn: str, bengali_script: str) -> dict[str, Any]:
    """Agent 7: Generate platform-specific SEO metadata (YT Shorts, FB Reels, IG Reels, TikTok)."""
    system_prompt = (
        "You are the independent SEO & Growth Agent for Robiul AI Studio. "
        "Create platform-specific metadata for a 60-second Bangladeshi Bengali educational short. "
        "RULES: Do NOT invent search volume numbers or ranking guarantees. Avoid clickbait or keyword stuffing. "
        "Return ONLY valid JSON with keys:\n"
        "- 'youtube_shorts': {'title_variations': [3 strings], 'description': string, 'tags': [list], 'hashtags': [list]}\n"
        "- 'facebook_reels': {'caption': string, 'hashtags': [list]}\n"
        "- 'instagram_reels': {'caption': string, 'hashtags': [list]}\n"
        "- 'tiktok': {'caption': string, 'hashtags': [list]}\n"
        "- 'thumbnail_strategy': {'text_overlay_bn': string, 'visual_hook': string}\n"
        "- 'keywords_bn_en': [list of relevant Bengali and English keywords]"
    )
    user_prompt = f"Topic: {title_bn}\n\nScript:\n{bengali_script}"
    raw = await call_free_llm("smart-writer", system_prompt, user_prompt, agent_name="seo_growth", temperature=0.6)
    return _parse_json_response(raw)
