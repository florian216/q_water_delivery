import numpy as np
from qiskit.circuit.library import qaoa_ansatz
from qiskit.primitives import StatevectorSampler
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_optimization import QuadraticProgram
from qiskit_optimization.algorithms import MinimumEigenOptimizer
from qiskit_optimization.minimum_eigensolvers import NumPyMinimumEigensolver
from scipy.optimize import minimize


def to_quadratic_program(Q, const):
    """QUBO numpy (min x^T Q x + const) -> QuadraticProgram Qiskit."""
    qp = QuadraticProgram("water_delivery")
    qp.binary_var_list(Q.shape[0], name="x")
    qp.minimize(constant=const, quadratic=Q)
    return qp


def create_qaoa(Q, const, p=3):
    """Construit le QuadraticProgram et le circuit QAOA mesuré (paramètres γ/β libres).

    Le qubit i correspond à la variable x_i (bit 1 <=> x_i = 1).
    """
    qp = to_quadratic_program(Q, const)
    hamiltonian, _ = qp.to_ising()
    circuit = qaoa_ansatz(hamiltonian, reps=p)
    circuit.measure_all()
    return qp, circuit


def qubo_energy(Q, const, x):
    return float(x @ Q @ x + const)


def bitstring_to_x(bitstring):
    """Bitstring Qiskit (little-endian : qubit 0 à droite) -> vecteur x."""
    return np.array([int(b) for b in reversed(bitstring)])


def run_qaoa(Q, const, circuit, backend=None, sampler=None, shots=1024, maxiter=300, seed=None):
    """Exécute le circuit QAOA sur un simulateur et optimise γ/β (COBYLA).

    - backend : backend Qiskit (ex. AerSimulator()) pour transpiler le circuit ;
      None -> pas de transpilation (simulateur idéal).
    - sampler : SamplerV2 (ex. qiskit_aer.primitives.SamplerV2(), BackendSamplerV2(backend=...)) ;
      None -> StatevectorSampler.
    """
    sampler = sampler or StatevectorSampler(seed=seed)
    if backend is not None:
        circuit = generate_preset_pass_manager(optimization_level=1, backend=backend).run(circuit)
    else:
        circuit = circuit.decompose(reps=2)

    def sample(params):
        result = sampler.run([(circuit, params)], shots=shots).result()[0]
        return result.data.meas.get_counts()

    def expected_energy(counts):
        return sum(c * qubo_energy(Q, const, bitstring_to_x(b)) for b, c in counts.items()) / shots

    history = []

    def cost(params):
        energy = expected_energy(sample(params))
        history.append(energy)
        return energy

    rng = np.random.default_rng(seed)
    x0 = rng.uniform(0, np.pi, circuit.num_parameters)
    opt = minimize(cost, x0, method="COBYLA", options={"maxiter": maxiter})

    # Échantillonnage final avec les angles optimaux : on garde la meilleure solution mesurée.
    counts = sample(opt.x)
    best = min(counts, key=lambda b: qubo_energy(Q, const, bitstring_to_x(b)))
    x = bitstring_to_x(best)
    return {
        "x": x,
        "fval": qubo_energy(Q, const, x),
        "counts": counts,
        "optimal_params": dict(zip(circuit.parameters, opt.x)),
        "optimal_circuit": circuit.assign_parameters(opt.x),
        "history": history,
    }


def solve_exact(qp):
    """Solution exacte (référence) par diagonalisation."""
    return MinimumEigenOptimizer(NumPyMinimumEigensolver()).solve(qp)
