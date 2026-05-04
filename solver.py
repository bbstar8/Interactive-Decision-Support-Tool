import pulp
import pandas as pd


def solve_transportation(supply, demand, costs):
    """
    Solve a transportation problem using linear programming.

    Parameters:
        supply  : list of supply values, one per source e.g. [100, 200, 150]
        demand  : list of demand values, one per destination e.g. [120, 180, 150]
        costs   : 2D list of unit costs [sources x destinations]
                  e.g. [[2, 3, 1], [5, 4, 8], [5, 6, 8]]

    Returns:
        dict with keys:
            status        - "Optimal" or "Infeasible"
            total_cost    - minimum total transportation cost
            allocations   - 2D list of units shipped from each source to each destination
            shadow_prices - dict with 'supply' and 'demand' dual values (for sensitivity)
    """

    num_sources = len(supply)
    num_destinations = len(demand)

    # --- Validate inputs ---
    total_supply = sum(supply)
    total_demand = sum(demand)
    if total_supply != total_demand:
        # Balance the problem by adding a dummy source or destination
        if total_supply > total_demand:
            demand = list(demand) + [total_supply - total_demand]
            costs = [row + [0] for row in costs]
            num_destinations += 1
        else:
            supply = list(supply) + [total_demand - total_supply]
            costs = costs + [[0] * num_destinations]
            num_sources += 1

    # --- Build the LP model ---
    model = pulp.LpProblem("Transportation_Problem", pulp.LpMinimize)

    # Decision variables: x[i][j] = units shipped from source i to destination j
    x = [
        [pulp.LpVariable(f"x_{i}_{j}", lowBound=0) for j in range(num_destinations)]
        for i in range(num_sources)
    ]

    # Objective: minimise total cost
    model += pulp.lpSum(
        costs[i][j] * x[i][j]
        for i in range(num_sources)
        for j in range(num_destinations)
    )

    # Supply constraints: total shipped from source i = supply[i]
    supply_constraints = []
    for i in range(num_sources):
        c = pulp.lpSum(x[i][j] for j in range(num_destinations)) == supply[i]
        model += c
        supply_constraints.append(c)

    # Demand constraints: total received at destination j = demand[j]
    demand_constraints = []
    for j in range(num_destinations):
        c = pulp.lpSum(x[i][j] for i in range(num_sources)) == demand[j]
        model += c
        demand_constraints.append(c)

    # --- Solve ---
    model.solve(pulp.PULP_CBC_CMD(msg=0))

    if pulp.LpStatus[model.status] != "Optimal":
        return {"status": "Infeasible", "total_cost": None, "allocations": None, "shadow_prices": None}

    # --- Extract results ---
    allocations = [
        [pulp.value(x[i][j]) for j in range(num_destinations)]
        for i in range(num_sources)
    ]

    total_cost = pulp.value(model.objective)

    # Shadow prices (dual values) for sensitivity analysis
    shadow_prices = {
        "supply": [c.pi for c in supply_constraints],
        "demand": [c.pi for c in demand_constraints],
    }

    return {
        "status": "Optimal",
        "total_cost": round(total_cost, 2),
        "allocations": allocations,
        "shadow_prices": shadow_prices,
    }


def sensitivity_analysis(supply, demand, costs, result):
    """
    Perform basic sensitivity analysis on the optimal solution.

    Returns a list of dicts describing each route's reduced cost
    and whether it is basic (used) or non-basic (unused).
    """
    if result["status"] != "Optimal":
        return []

    rows = []
    allocs = result["allocations"]
    sp = result["shadow_prices"]

    for i in range(len(supply)):
        for j in range(len(demand)):
            allocated = allocs[i][j] if allocs[i][j] else 0
            u_i = sp["supply"][i] if sp["supply"][i] is not None else 0
            v_j = sp["demand"][j] if sp["demand"][j] is not None else 0
            reduced_cost = costs[i][j] - u_i - v_j
            rows.append({
                "Route": f"S{i+1} → D{j+1}",
                "Cost": costs[i][j],
                "Allocated": round(allocated, 2),
                "Shadow price (u+v)": round(u_i + v_j, 4),
                "Reduced cost": round(reduced_cost, 4),
                "Status": "Basic (used)" if allocated > 0 else "Non-basic",
            })

    return rows


# --- Quick test when run directly ---
if __name__ == "__main__":
    # Classic 3-source, 3-destination example
    supply = [100, 200, 150]
    demand = [120, 180, 150]
    costs  = [
        [2, 3, 1],
        [5, 4, 8],
        [5, 6, 8],
    ]

    result = solve_transportation(supply, demand, costs)
    print("Status     :", result["status"])
    print("Total cost :", result["total_cost"])
    print("Allocations:")
    for i, row in enumerate(result["allocations"]):
        print(f"  Source {i+1}: {row}")

    print("\nSensitivity analysis:")
    rows = sensitivity_analysis(supply, demand, costs, result)
    df = pd.DataFrame(rows)
    print(df.to_string(index=False))
