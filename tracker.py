from collections import defaultdict


class Tracker:
    def __init__(self):
        self.total_tokens = 0
        self.total_cost = 0.0
        self.source_stats: dict[str, dict] = {}
        self._company_costs: dict[str, float] = defaultdict(float)
        self._company_durations: dict[str, float] = defaultdict(float)

    def record_agent(
        self,
        company: str,
        source: str,
        success: bool,
        tokens_used: int,
        cost_usd: float,
        duration: float,
        error: str | None = None,
    ):
        self.total_tokens += tokens_used
        self.total_cost += cost_usd
        self._company_costs[company] += cost_usd
        self._company_durations[company] += duration

        if source not in self.source_stats:
            self.source_stats[source] = {
                "attempted": 0,
                "succeeded": 0,
                "failures": [],
            }

        stats = self.source_stats[source]
        stats["attempted"] += 1
        if success:
            stats["succeeded"] += 1
        elif error:
            stats["failures"].append((company, error))

    def company_cost(self, company: str) -> float:
        return self._company_costs[company]

    def company_duration(self, company: str) -> float:
        return self._company_durations[company]

    def summary(self) -> dict:
        sources = {}
        for source, stats in self.source_stats.items():
            attempted = stats["attempted"]
            succeeded = stats["succeeded"]
            sources[source] = {
                "attempted": attempted,
                "succeeded": succeeded,
                "success_rate": succeeded / attempted if attempted > 0 else 0.0,
                "failures": stats["failures"],
            }
        return {
            "total_tokens": self.total_tokens,
            "total_cost": self.total_cost,
            "sources": sources,
            "company_costs": dict(self._company_costs),
        }
