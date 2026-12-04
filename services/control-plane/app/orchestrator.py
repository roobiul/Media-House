"""Main Manager Orchestrator using LangGraph (Phase 3)."""

import json
from typing import Any, Optional, TypedDict

from langgraph.graph import END, StateGraph

from .agents import (
    run_bengali_scriptwriter_agent,
    run_director_storyboard_agent,
    run_research_agent,
    run_seo_growth_agent,
)
from .db import get_db_connection
from .llm_gateway import QuotaExhaustedError
from .telegram import send_telegram_message


class ProductionState(TypedDict, total=False):
    niche_hint: str
    topics: list[dict[str, Any]]
    selected_topic: dict[str, Any]
    topic_id: str
    bengali_script: str
    storyboard: dict[str, Any]
    script_id: str
    seo_report: dict[str, Any]
    render_job_id: str
    error: Optional[str]


async def _research_node(state: ProductionState) -> ProductionState:
    result = await run_research_agent(state.get("niche_hint", "small business mistakes in Bangladesh"))
    topics = result.get("topics", [])
    if not topics:
        return {"error": "Research Agent returned no topics."}

    top = topics[0]
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO topics (title, category, trend_score, status, notes)
                VALUES (%s, %s, %s, 'SELECTED', %s)
                RETURNING id;
                """,
                (
                    top.get("title_bn", "Untitled Topic"),
                    top.get("category", "awareness"),
                    float(top.get("trend_score", 80.0)),
                    top.get("educational_lesson", ""),
                ),
            )
            topic_id = str(cur.fetchone()["id"])
            conn.commit()

    return {"topics": topics, "selected_topic": top, "topic_id": topic_id}


async def _script_node(state: ProductionState) -> ProductionState:
    if state.get("error"):
        return {}
    topic = state["selected_topic"]
    script = await run_bengali_scriptwriter_agent(
        topic.get("title_bn", ""),
        topic.get("educational_lesson", ""),
    )
    return {"bengali_script": script}


async def _storyboard_node(state: ProductionState) -> ProductionState:
    if state.get("error"):
        return {}
    storyboard = await run_director_storyboard_agent(state["bengali_script"])

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO scripts_storyboards
                    (topic_id, format, target_duration_sec, bengali_script, storyboard_json, status)
                VALUES (%s, 'VERTICAL_SHORT_9_16', 60, %s, %s::jsonb, 'READY_FOR_PRODUCTION')
                RETURNING id;
                """,
                (state["topic_id"], state["bengali_script"], json.dumps(storyboard)),
            )
            script_id = str(cur.fetchone()["id"])
            conn.commit()

    return {"storyboard": storyboard, "script_id": script_id}


async def _seo_node(state: ProductionState) -> ProductionState:
    if state.get("error"):
        return {}
    topic = state["selected_topic"]
    seo_report = await run_seo_growth_agent(topic.get("title_bn", ""), state["bengali_script"])
    return {"seo_report": seo_report}


async def _enqueue_worker_node(state: ProductionState) -> ProductionState:
    if state.get("error"):
        return {}

    payload = {
        "topic": state["selected_topic"],
        "bengali_script": state["bengali_script"],
        "storyboard": state["storyboard"],
        "seo_report": state["seo_report"],
    }
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO render_jobs (script_id, job_type, priority, status, payload)
                VALUES (%s, 'FULL_SHORT_PIPELINE', 8, 'PENDING_LOCAL_GPU', %s::jsonb)
                RETURNING id;
                """,
                (state["script_id"], json.dumps(payload)),
            )
            render_job_id = str(cur.fetchone()["id"])
            conn.commit()

    title_bn = state["selected_topic"].get("title_bn", "New Short")
    scenes_count = len(state.get("storyboard", {}).get("scenes", []))
    await send_telegram_message(
        f"🎬 <b>New Short Ready for Local GPU</b>\n"
        f"Topic: {title_bn}\n"
        f"Scenes: {scenes_count} (9:16, 60s)\n"
        f"Job ID: <code>{render_job_id}</code>\n"
        f"Status: <i>Waiting for Local GPU Worker</i>"
    )
    return {"render_job_id": render_job_id}


def build_production_graph():
    """Compile the Phase 3 LangGraph workflow."""
    graph = StateGraph(ProductionState)
    graph.add_node("research", _research_node)
    graph.add_node("script", _script_node)
    graph.add_node("storyboard", _storyboard_node)
    graph.add_node("seo", _seo_node)
    graph.add_node("enqueue", _enqueue_worker_node)

    graph.set_entry_point("research")
    graph.add_edge("research", "script")
    graph.add_edge("script", "storyboard")
    graph.add_edge("storyboard", "seo")
    graph.add_edge("seo", "enqueue")
    graph.add_edge("enqueue", END)
    return graph.compile()


async def run_text_production_pipeline(niche_hint: str) -> ProductionState:
    """Execute Research -> Bengali Script -> Storyboard -> SEO -> Queue for Local GPU."""
    workflow = build_production_graph()
    try:
        return await workflow.ainvoke({"niche_hint": niche_hint})
    except QuotaExhaustedError as exc:
        await send_telegram_message(
            f"⚠️ <b>Pipeline Paused (Free Quota Limit)</b>\n{exc}"
        )
        return {"error": str(exc)}
