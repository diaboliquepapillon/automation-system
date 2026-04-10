from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


class ProcessDataTask:
    name = "process_data"

    def run(self, context: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
        raw_items = context.get("raw_items", [])
        if not raw_items:
            context["processed_df"] = pd.DataFrame()
            context["processed_count"] = 0
            return context

        df = pd.DataFrame(raw_items)
        if config.get("drop_duplicates_on"):
            df = df.drop_duplicates(subset=config["drop_duplicates_on"])
        if config.get("fill_na"):
            df = df.fillna(config["fill_na"])
        if config.get("select_columns"):
            cols = [c for c in config["select_columns"] if c in df.columns]
            df = df[cols]
        if config.get("rename_columns"):
            df = df.rename(columns=config["rename_columns"])

        context["processed_df"] = df
        context["processed_count"] = len(df)
        context["threshold_exceeded"] = len(df) >= config.get("threshold_count", 100)
        return context


class SaveResultsTask:
    name = "save_results"

    def run(self, context: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
        output_dir = Path(config.get("output_dir", "outputs"))
        output_dir.mkdir(parents=True, exist_ok=True)

        pipeline_name = context.get("pipeline", "pipeline")
        df = context.get("processed_df")
        if df is None:
            raise ValueError("No processed data in context. Run process_data first.")

        if config.get("export_csv", True):
            csv_path = output_dir / f"{pipeline_name}.csv"
            df.to_csv(csv_path, index=False)
            context["csv_output_path"] = str(csv_path)

        if config.get("export_json", True):
            json_path = output_dir / f"{pipeline_name}.json"
            df.to_json(json_path, orient="records", indent=2)
            context["json_output_path"] = str(json_path)

        return context
