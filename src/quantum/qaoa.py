import numpy as np
from qiskit.primitives import StatevectorSampler
from qiskit_optimization import QuadraticProgram
from qiskit_optimization.algorithms import MinimumEigenOptimizer
from qiskit_optimization.minimum_eigensolvers import QAOA, NumPyMinimumEigensolver
from qiskit_optimization.optimizers import COBYLA


def to_quadratic_program(Q, const):
    """QUBO numpy (min x^T Q x + const) -> QuadraticProgram Qiskit."""
    qp = QuadraticProgram("water_delivery")
    qp.binary_var_list(Q.shape[0], name="x")
    qp.minimize(constant=const, quadratic=Q)
    return qp


def solve_qaoa(Q, const, p=3, maxiter=300):
    """Résout le QUBO par diagonalisation exacte (référence) puis par QAOA."""
    qp = to_quadratic_program(Q, const)
    exact = MinimumEigenOptimizer(NumPyMinimumEigensolver()).solve(qp)
    qaoa = QAOA(sampler=StatevectorSampler(), optimizer=COBYLA(maxiter=maxiter), reps=p)
    result = MinimumEigenOptimizer(qaoa).solve(qp)
    return exact, result


if __name__ == "__main__":
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from pre_treatment import provinces
    from qubo_formulation import REGION_EDGES, gen_w, water_qubo

    df = provinces()
    S = 3
    p = 3

    w = gen_w(REGION_EDGES, df["population_est"].values)
    Q, const = water_qubo(w, S)

    np.set_printoptions(precision=3, suppress=True, linewidth=200)
    print(f"QUBO Q ({Q.shape[0]}x{Q.shape[1]}), S={S}, mu={Q[0, 1]:.3f} :\n{Q}\n")
    print(f"Constante : {const:.3f}\n")

    exact, result = solve_qaoa(Q, const, p)
    print(f"Exact : x = {exact.x.astype(int)}, E = {exact.fval:.4f}")
    print(f"QAOA  : x = {result.x.astype(int)}, E = {result.fval:.4f}")
    print(f"Régions choisies : {np.flatnonzero(result.x).tolist()}")
