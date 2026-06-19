#!/usr/bin/env python3
"""
Recompute estimated_cost for llm_usage_logs rows that were stored with 0.

Usage logged before the pricing table knew the production model names
(deepseek-v4-flash / deepseek-v4-pro) carries estimated_cost=0 even though
token counts were captured. This recomputes those rows with the current
pricing table so dashboard cost tiles include historical usage.

Usage:
    python scripts/backfill_llm_costs.py            # dry run, prints what would change
    python scripts/backfill_llm_costs.py --apply    # write the recomputed costs
"""

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from config import get_config_main
from src.domain.sql_models import LLMUsageLog


async def main(apply: bool) -> None:
    config = get_config_main()
    engine = create_async_engine(config.database.db_uri)

    async with AsyncSession(engine) as session:
        result = await session.execute(
            select(LLMUsageLog).where(
                LLMUsageLog.estimated_cost == 0,
                LLMUsageLog.total_tokens > 0,
            )
        )
        rows = result.scalars().all()

        updated = 0
        by_model: dict[str, int] = {}
        for row in rows:
            cost = config.llm.estimate_cost(
                row.model, row.prompt_tokens, row.completion_tokens
            )
            if cost > 0:
                row.estimated_cost = cost
                updated += 1
                by_model[row.model] = by_model.get(row.model, 0) + 1

        if apply:
            await session.commit()

    await engine.dispose()

    mode = "updated" if apply else "would update (dry run, use --apply)"
    print(f"{mode}: {updated}/{len(rows)} zero-cost rows")
    for model, count in sorted(by_model.items()):
        print(f"  {model}: {count}")
    still_zero = len(rows) - updated
    if still_zero:
        print(f"left at 0 (no pricing entry, e.g. free-tier models): {still_zero}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write changes")
    args = parser.parse_args()
    asyncio.run(main(args.apply))
