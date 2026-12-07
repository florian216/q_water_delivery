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