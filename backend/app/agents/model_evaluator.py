
from time import perf_counter


class ModelEvaluator:

    def __init__(self):
        self.records = []

    def evaluate(
        self,
        provider_name: str,
        operation: str,
        generation_function,
        estimated_cost: float = 0.0
    ):

        start_time = perf_counter()

        try:

            result = generation_function()

            latency_ms = round(
                (perf_counter() - start_time) * 1000,
                2
            )

            success = (
                isinstance(result, dict)
                and result.get("status") == "completed"
                and isinstance(result.get("output"), dict)
            )

            record = {
                "provider": provider_name,
                "operation": operation,
                "success": success,
                "latency_ms": latency_ms,
                "estimated_cost": estimated_cost
            }

            self.records.append(record)

            return {
                "result": result,
                "evaluation": record
            }

        except Exception as error:

            latency_ms = round(
                (perf_counter() - start_time) * 1000,
                2
            )

            record = {
                "provider": provider_name,
                "operation": operation,
                "success": False,
                "latency_ms": latency_ms,
                "estimated_cost": estimated_cost,
                "error": str(error)
            }

            self.records.append(record)

            raise

    def summary(self):

        total = len(self.records)

        successful = sum(
            1 for record in self.records
            if record["success"]
        )

        average_latency = (
            sum(r["latency_ms"] for r in self.records) / total
            if total else 0
        )

        total_cost = sum(
            r["estimated_cost"] for r in self.records
        )

        return {
            "total_runs": total,
            "successful_runs": successful,
            "failed_runs": total - successful,
            "success_rate": round(
                successful / total * 100, 2
            ) if total else 0,
            "average_latency_ms": round(average_latency, 2),
            "estimated_total_cost": round(total_cost, 4)
        }
