import sys
import os
import asyncio
import json
from datetime import datetime

# Add the current directory to sys.path to ensure imports work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.workflow import run_agent_workflow_async

# Updated path to match current workspace
TASK_DESCRIPTION = """Based on the observability data collected during the fault injection period in namespace ts0 from '2025-07-23 14:10:23' to '2025-07-23 14:14:23' UTC, in contrast, the normal time is between '2025-07-23 14:06:23' to '2025-07-23 14:10:23' UTC, analyze the span metrics, trace data, logs to identify which service is the root cause. Perform Root Cause Analysis (RCA) on the parquet files in the question_3 directory.

    You are an expert SRE agent equipped with powerful data analysis tools. Your task is to perform a comprehensive Root Cause Analysis (RCA) using the provided tools.

    **CRITICAL INSTRUCTIONS FOR ALL AGENTS (ESPECIALLY CODER):**
    1. **DO NOT PLAN**: Do not write "I will do X". JUST DO IT. Call the tools immediately.
    2. **USE TOOLS**: You have access to `query_parquet_files`, `get_schema`, `list_tables_in_directory`. USE THEM.
    3. **NO PREAMBLE**: Do not explain your strategy. Start by listing tables or querying data.
    4. **CONTINUOUS EXECUTION**: Keep calling tools until you have the answer.

    **Analysis Workflow (EXECUTE THESE STEPS USING TOOLS IMMEDIATELY):**

    Step 1: Discover and Understand Data Structure
    - CALL `list_tables_in_directory` with directory='/home/nn/SOTA-agents/deer-flow/question_3' NOW.
    - CALL `get_schema` ONLY for the most important files: `conclusion.parquet`, `abnormal_logs.parquet`, `normal_logs.parquet`, `abnormal_traces.parquet`, `normal_traces.parquet`.
    - **CRITICAL**: Do not waste time getting schema for every single file if not needed.

    Step 2: Understand the High-Level Problem Overview
    - CALL `query_parquet_files` to read the conclusion.parquet file IMMEDIATELY after getting schema.
    - Query: `SELECT * FROM 'conclusion.parquet'`
    - Extract and summarize the high-level problem description.

    Step 3: Analyze Anomalous Data
    - CALL `query_parquet_files` to extract anomalous data.
    - Query Example for Anomalous Period:
      ```sql
      SELECT "attr.k8s.service.name", level, COUNT(*) as count 
      FROM 'abnormal_logs.parquet'
      WHERE time >= TIMESTAMP '2025-07-23 14:10:23' 
        AND time <= TIMESTAMP '2025-07-23 14:14:23'
      GROUP BY "attr.k8s.service.name", level 
      ORDER BY count DESC 
      LIMIT 50
      ```

    Step 4: Compare with Normal Data  
    - CALL `query_parquet_files` to extract baseline/normal data.
    - Query Example for Normal Period:
      ```sql
      SELECT "attr.k8s.service.name", COUNT(*) as error_count 
      FROM 'normal_logs.parquet'
      WHERE level = 'ERROR' 
        AND time >= TIMESTAMP '2025-07-23 14:06:23' 
        AND time < TIMESTAMP '2025-07-23 14:10:23'
      GROUP BY "attr.k8s.service.name" 
      ORDER BY error_count DESC 
      LIMIT 20
      ```

    Step 5: Iterative Multi-Round Analysis
    - Generate additional queries to investigate deeper.
    - Follow the chain of causality across services and components.

    Step 6: Determine Root Cause
    - Synthesize all findings.
    - Identify the service or component that initiated the problem.

    **Final Answer Requirements (FOR REPORTER):**
    - The final report MUST NOT be a full markdown report.
    - It MUST be a single line in the following exact format:
      Root cause service: [service-name]
    - Do not include any headers, introductions, or conclusions.
    - Just the single line.
    - Example:
      Root cause service: ts-food-service

    **Important Requirements:**
    - Always use reasonable LIMIT values in SQL queries (≤100 rows recommended)
    - Document your reasoning at each step
    - If a query returns too much data, refine it with more specific filters
    - The final answer MUST be in the format: "Root cause service: [service-name]"
    - Do not include any other text in the final answer line, only the service name after the colon

    **SQL Query Best Practices:**
    - **CORRECT SYNTAX**: To query a parquet file, use single quotes around the path: `SELECT * FROM '/path/to/file.parquet'`. DO NOT use backticks or `parquet.` prefix.
    - **COLUMN NAMES**: If a column name contains dots (e.g., `attr.service.name`), you MUST enclose it in double quotes: `SELECT "attr.service.name" FROM ...`.
    - Always use reasonable LIMIT values in SQL queries (≤100 rows recommended)
    - When querying with timestamps in parquet files:
      * The 'time' column is stored as datetime64[ns, UTC] type
    - If a query returns too much data, refine it with more specific filters
"""

async def main():
    print("Starting Automated RCA Analysis...")
    final_state = await run_agent_workflow_async(
        user_input=TASK_DESCRIPTION,
        debug=True,
        max_plan_iterations=5,
        max_step_num=10,
        enable_background_investigation=False,
        enable_clarification=False
    )
    
    # Helper to serialize non-serializable objects
    def json_serial(obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if hasattr(obj, "dict"):
            return obj.dict()
        if hasattr(obj, "to_dict"):
            return obj.to_dict()
        if hasattr(obj, "content"): # Handle LangChain messages
             return {
                 "type": obj.type,
                 "content": obj.content,
                 "additional_kwargs": obj.additional_kwargs,
                 "response_metadata": obj.response_metadata if hasattr(obj, "response_metadata") else {}
             }
        return str(obj)

    print("Analysis complete. Saving trajectory to output.json...")
    if final_state:
        try:
            with open("output.json", "w") as f:
                json.dump(final_state, f, default=json_serial, indent=2)
            print("Trajectory saved to output.json")
        except Exception as e:
            print(f"Error saving trajectory: {e}")
            # Fallback: try to save just messages if full state fails
            if "messages" in final_state:
                print("Attempting to save just messages...")
                try:
                    with open("output.json", "w") as f:
                        json.dump(final_state["messages"], f, default=json_serial, indent=2)
                    print("Messages saved to output.json")
                except Exception as e2:
                    print(f"Error saving messages: {e2}")
    else:
        print("No final state returned.")

if __name__ == "__main__":
    asyncio.run(main())
