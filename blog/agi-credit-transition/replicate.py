"""Reproduce four output paths and five adoption-duration thresholds from the AGI credit essay.
Run: python replicate.py
Requires Python 3, NumPy and SciPy. Writes paths.csv in the current directory.
Times are years from 10% adoption. Output is indexed to 100 before adoption.
The adoption share is evaluated analytically, leaving seven ODEs to integrate.
"""
import csv
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.special import expit


def simulate(duration, liquidity, recovery=3.0, annual_equity=0.0, end=100):
    """Return a function giving indexed output at times between 0 and end."""
    rate = 2 * math.log(9) / duration
    midpoint = duration / 2
    initial_adoption = 1e-7
    start = midpoint + math.log(initial_adoption / (1 - initial_adoption)) / rate
    initial_income = 0.8 * initial_adoption / (1 + rate * recovery)
    state = [initial_income, 1.0, 1.0, 0.0, 1.35, 1.0, 0.0]

    def solve_segment(left, right, state, facility, equity):
        def rhs(t, state):
            income, utilization, loans, risk, capital, funding, official_loans = state
            adoption = expit(rate * (t - midpoint))
            cash_flow = 1.5 ** adoption * utilization * (1 - 0.8 * adoption + income)
            exposure = min(1.0, max(0.0, (0.95 - cash_flow) / 0.30))
            capital_limit = min(1.0, capital)
            private = min(capital_limit, funding)
            official = facility * max(0.0, capital_limit - funding)
            loss = 0.10 * risk * loans
            return [
                (0.8 * adoption - income) / recovery,
                (0.4 + 0.6 * loans - utilization) / 0.50,
                (private + official - loans) / 0.25 - loss,
                (exposure - risk) / 0.50,
                0.02 + (0.025 * loans - loss + equity) / 0.10 - 0.20 * capital,
                (1 - 0.85 * risk - funding) / 0.25,
                (official - official_loans) / 0.25,
            ]

        result = solve_ivp(rhs, (left, right), state, method="LSODA",
                           rtol=2e-9, atol=2e-11, max_step=0.25, dense_output=True)
        if not result.success:
            raise RuntimeError(result.message)
        return result

    # Activate refinancing at 10% adoption; capital purchases last five years.
    prior = solve_segment(start, 0, state, 0, 0)
    first = solve_segment(0, 5, prior.y[:, -1], liquidity, annual_equity)
    later = solve_segment(5, end, first.y[:, -1], liquidity, 0)

    def output(t):
        trajectory = first if t <= 5 else later
        adoption = expit(rate * (t - midpoint))
        return float(100 * 1.5 ** adoption * trajectory.sol(t)[1])

    return output


def boundary(liquidity, recovery, lower, upper):
    # Both equilibria (61.88 and 150) lie far from the classification midpoint.
    def recovers(duration):
        return simulate(duration, liquidity, recovery)(100) > 110

    if recovers(lower) or not recovers(upper):
        raise ValueError("The endpoints do not bracket the transition")
    while upper - lower > 0.00005:
        middle = (lower + upper) / 2
        if recovers(middle):
            upper = middle
        else:
            lower = middle
    return (lower + upper) / 2


if __name__ == "__main__":
    for liquidity, recovery, bracket in [(0, 3, (4, 6)), (1, 2, (0.5, 2)),
                                         (1, 3, (3, 4)), (1, 4, (5, 7)),
                                         (1, 6, (9, 11))]:
        value = boundary(liquidity, recovery, *bracket)
        print(f"Liquidity {liquidity}, recovery {recovery} y: T* = {value:.4f} y")
    scenarios = {"four_year_unassisted": (4, 0, 3, 0),
                 "four_year_liquidity": (4, 1, 3, 0),
                 "two_year_liquidity": (2, 1, 3, 0),
                 "two_year_liquidity_equity": (2, 1, 3, 0.015)}
    paths = {name: simulate(*settings) for name, settings in scenarios.items()}
    with open("paths.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["years_after_10pct_adoption", *paths])
        for t in np.arange(0, 25.01, 0.25):
            writer.writerow([f"{t:.2f}", *(f"{path(t):.5f}" for path in paths.values())])
    for name, path in paths.items():
        print(f"{name}: year 100 output = {path(100):.3f}")
