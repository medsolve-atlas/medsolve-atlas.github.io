"""Verify the MS-O001 left-weight certificate using Python's standard library."""

import json
from fractions import Fraction
from pathlib import Path


def require(condition, description):
    if not condition:
        raise ValueError(description)


def verify():
    protocol_path = Path(__file__).resolve().parents[1] / "protocols" / "MS-O001.json"
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    require(protocol["problem_id"] == "MS-O001", "Wrong problem")
    matrices = [
        [[Fraction(value) for value in row] for row in matrix]
        for matrix in protocol["matrices"]
    ]
    require(len(matrices) == 2, "Expected two registered matrices")
    # Write lambda = a + b*r where r = sqrt(3). For the row l = (r, 1),
    # the entries of lambda*l are 3*b + a*r and a + b*r, respectively.
    a, b = Fraction(1, 2), Fraction(1, 5)
    residuals = []
    for matrix in matrices:
        require(len(matrix) == 2 and all(len(row) == 2 for row in matrix),
                "Expected a two-type model")
        require(all(value >= 0 for row in matrix for value in row), "Negative mean")
        (m00, m01), (m10, m11) = matrix
        residuals.append(((3*b - m10, a - m00), (a - m11, b - m01)))
    require(residuals[0] == ((0, 0), (0, 0)), "First matrix must attain lambda")
    require(residuals[1] == ((Fraction(-2, 5), Fraction(1, 4)),
                             (Fraction(1, 10), Fraction(-1, 20))),
            "Second matrix does not match the stated residuals")
    # These two residuals are positive exactly when 8/5 < r < 2.
    require(Fraction(8, 5)**2 < 3 < 2**2, "Second matrix sign check failed")

    lower, upper = Fraction("0.84641016"), Fraction("0.84641017")
    require(a < lower and ((lower - a)/b)**2 < 3 < ((upper - a)/b)**2,
            "Failed to enclose lambda")
    require(upper - lower == Fraction(1, 10**8) and upper < 1,
            "Interval fails the accuracy or extinction requirement")
    # Replay the upper endpoint without algebraic numbers. Test columns
    # because the certificate multiplies each parent-row matrix on the left.
    weight = (173205081, 100000000)
    for matrix in matrices:
        for j in range(2):
            weighted_sum = sum(weight[i] * matrix[i][j] for i in range(2))
            require(weighted_sum <= upper * weight[j], "Rational upper bound failed")

    print("PASS MS-O001: joint spectral radius = 1/2 + sqrt(3)/5")
    print("Certified interval: [0.84641016, 0.84641017]; width 1/100000000")
    print("Verified two left-weight inequalities and the rational upper certificate.")


if __name__ == "__main__":
    verify()
