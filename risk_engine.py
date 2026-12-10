
import pandas as pd


# --------------------------------------------------
# 1. CLASSIFY THE CRYPTOGRAPHIC ALGORITHM
# --------------------------------------------------

QUANTUM_VULNERABLE = "Quantum-vulnerable"
SYMMETRIC_REVIEW = "Symmetric — review security margin"
SYMMETRIC_STRONG = "Symmetric — stronger quantum security margin"
UNKNOWN = "Unknown — requires review"
PQC_KEY_ESTABLISHMENT = "Post-quantum — key establishment"
PQC_SIGNATURE = "Post-quantum — digital signatures"


def classify_algorithm(algorithm, key_size):

    algorithm = str(algorithm).strip().upper()

    try:
        key_size = int(key_size)
    except (ValueError, TypeError):
        key_size = 0

    # Classical public-key cryptography
    if algorithm in [
        "RSA", "ECDSA", "ECDH", "DH", "DSA",
        "ED25519", "X25519"
    ]:
        return (
            QUANTUM_VULNERABLE,
            "A sufficiently capable quantum computer could use "
            "Shor's algorithm to threaten this classical public-key algorithm."
        )

    # Post-quantum key establishment
    if algorithm == "ML-KEM":
        return (
            PQC_KEY_ESTABLISHMENT,
            "ML-KEM is a standardised post-quantum key-encapsulation "
            "mechanism (NIST FIPS 203). Its implementation and "
            "surrounding system still require security review."
        )

    # Post-quantum digital signatures
    if algorithm in ["ML-DSA", "SLH-DSA"]:
        standard = "FIPS 204" if algorithm == "ML-DSA" else "FIPS 205"

        return (
            PQC_SIGNATURE,
            f"{algorithm} is a standardised post-quantum "
            f"digital-signature algorithm ({standard}). "
            "Its implementation and surrounding system still require review."
        )

    # Symmetric encryption
    if algorithm == "AES":

        if key_size == 256:
            return (
                SYMMETRIC_STRONG,
                "AES-256 retains a stronger security margin against "
                "the theoretical quadratic speedup from Grover's algorithm."
            )

        elif key_size in [128, 192]:
            return (
                SYMMETRIC_REVIEW,
                "AES is affected by Grover's algorithm in theory. "
                "Review whether a larger symmetric security margin is appropriate."
            )

        else:
            return (
                "Symmetric — review required",
                "This AES key size is not a standard AES key size "
                "and requires further security review."
            )

    if algorithm == "CHACHA20":
        return (
            SYMMETRIC_STRONG,
            "ChaCha20 uses a 256-bit key and is not broken by "
            "Shor's algorithm. Review the wider cryptographic system."
        )

    return (
        UNKNOWN,
        "The algorithm is not recognised by this assessment."
    )


# --------------------------------------------------
# 2. EXPLAIN THE MIGRATION PRIORITY SCORE
# --------------------------------------------------

def explain_risk(row, quantum_status):

    breakdown = []

    # Algorithm vulnerability
    if quantum_status == QUANTUM_VULNERABLE:
        points = 45
        reason = "The classical public-key algorithm is vulnerable to Shor's algorithm."

    elif quantum_status == SYMMETRIC_REVIEW:
        points = 20
        reason = "The symmetric algorithm requires a review of its quantum security margin."

    elif quantum_status == UNKNOWN:
        points = 25
        reason = "The algorithm could not be confidently classified."

    elif quantum_status in [PQC_KEY_ESTABLISHMENT, PQC_SIGNATURE]:
        points = 0
        reason = "A recognised post-quantum algorithm is already in use."

    else:
        points = 10
        reason = "The algorithm receives a baseline priority score."

    breakdown.append({
        "factor": "Algorithm vulnerability",
        "points": points,
        "max_points": 45,
        "reason": reason
    })

    # Data sensitivity
    sensitivity = str(row["data_sensitivity"]).strip().lower()

    points = {
        "high": 20,
        "medium": 12,
        "low": 5
    }.get(sensitivity, 10)

    breakdown.append({
        "factor": "Data sensitivity",
        "points": points,
        "max_points": 20,
        "reason": f"Data sensitivity is classified as {sensitivity}."
    })

    # Confidentiality lifetime
    try:
        years = float(row["confidentiality_years"])
    except (ValueError, TypeError):
        years = 0

    if years >= 15:
        points = 20
    elif years >= 5:
        points = 12
    elif years > 0:
        points = 5
    else:
        points = 0

    breakdown.append({
        "factor": "Confidentiality lifetime",
        "points": points,
        "max_points": 20,
        "reason": f"The data requires confidentiality for {years:g} years."
    })

    # System exposure
    exposure = str(row["exposure"]).strip().lower()

    points = {
        "internet-facing": 10,
        "internal": 5,
        "restricted": 2
    }.get(exposure, 5)

    breakdown.append({
        "factor": "System exposure",
        "points": points,
        "max_points": 10,
        "reason": f"The system is classified as {exposure}."
    })

    # Migration complexity
    complexity = str(row["migration_complexity"]).strip().lower()

    points = {
        "high": 5,
        "medium": 3,
        "low": 0
    }.get(complexity, 2)

    breakdown.append({
        "factor": "Migration complexity",
        "points": points,
        "max_points": 5,
        "reason": f"Migration complexity is classified as {complexity}."
    })

    return breakdown


def calculate_risk(row, quantum_status):

    breakdown = explain_risk(row, quantum_status)

    score = sum(item["points"] for item in breakdown)

    return min(score, 100)


# --------------------------------------------------
# 3. ASSESS HARVEST NOW, DECRYPT LATER EXPOSURE
# --------------------------------------------------

def determine_hndl_exposure(row, quantum_status):

    purpose = str(row["cryptographic_purpose"]).strip().lower()

    if purpose == "digital signatures":
        return "Not applicable — signature threat"

    if quantum_status == QUANTUM_VULNERABLE:

        try:
            years = float(row["confidentiality_years"])
        except (ValueError, TypeError):
            years = 0

        if years >= 15:
            return "High"

        elif years > 0:
            return "Medium"

        return "Low"

    return "Not established by this algorithm alone"


# --------------------------------------------------
# 4. DETERMINE MIGRATION PRIORITY LEVEL
# --------------------------------------------------

def determine_risk_level(score):

    if score >= 75:
        return "Critical"

    elif score >= 55:
        return "High"

    elif score >= 30:
        return "Moderate"

    return "Low"


# --------------------------------------------------
# 5. GENERATE GENERAL RECOMMENDATIONS
# --------------------------------------------------

def generate_recommendation(row, quantum_status):

    purpose = str(row["cryptographic_purpose"]).strip().lower()

    if quantum_status == QUANTUM_VULNERABLE:

        if purpose == "digital signatures":
            return (
                "Plan migration to post-quantum digital signatures. "
                "Review certificate and signature dependencies."
            )

        if purpose == "key exchange":
            return (
                "Prioritise migration planning. Assess suitable "
                "post-quantum key-establishment approaches."
            )

        return (
            "Review how this algorithm is used. Identify whether it "
            "supports key establishment, encryption or another function "
            "before selecting a replacement."
        )

    if quantum_status == SYMMETRIC_REVIEW:
        return (
            "Review key-size policy and consider whether a larger "
            "symmetric security margin is appropriate."
        )

    if quantum_status == UNKNOWN:
        return "Identify the algorithm and obtain a cryptographic review."

    if quantum_status in [PQC_KEY_ESTABLISHMENT, PQC_SIGNATURE]:
        return (
            "A recognised post-quantum algorithm is in use. "
            "Review implementation, configuration and dependencies "
            "to assess the wider system's readiness."
        )

    return (
        "Continue monitoring. Confirm that the wider system, "
        "including key establishment, is quantum-ready."
    )


# --------------------------------------------------
# 6. RECOMMEND POST-QUANTUM APPROACHES
# --------------------------------------------------

def recommend_replacement(row):

    algorithm = str(row["algorithm"]).strip().upper()
    purpose = str(row["cryptographic_purpose"]).strip().lower()

    # Already using post-quantum standards
    if algorithm == "ML-KEM":
        return "Already using ML-KEM (FIPS 203) — review implementation."

    if algorithm == "ML-DSA":
        return "Already using ML-DSA (FIPS 204) — review implementation."

    if algorithm == "SLH-DSA":
        return "Already using SLH-DSA (FIPS 205) — review implementation."

    # Key establishment
    if algorithm in ["ECDH", "DH"]:
        return (
            "ML-KEM (FIPS 203) — investigate for "
            "post-quantum key establishment."
        )

    if algorithm == "RSA" and purpose == "key exchange":
        return (
            "ML-KEM (FIPS 203) — investigate for "
            "post-quantum key establishment."
        )

    # Digital signatures
    if algorithm in ["RSA", "ECDSA", "DSA", "ED25519"] and "signature" in purpose:
        return (
            "ML-DSA (FIPS 204) or SLH-DSA (FIPS 205) — "
            "evaluate suitable post-quantum signature approaches."
        )

    if algorithm == "X25519":
        return (
            "ML-KEM (FIPS 203) — investigate for "
            "post-quantum key establishment."
        )

    # Symmetric encryption
    if algorithm == "AES":

        try:
            key_size = int(row["key_size"])
        except (ValueError, TypeError):
            key_size = 0

        if key_size in [128, 192]:
            return (
                "Review AES-256 — consider a larger "
                "symmetric security margin."
            )

        if key_size == 256:
            return (
                "Retain AES-256, subject to wider "
                "cryptographic system review."
            )

    if algorithm == "CHACHA20":
        return (
            "No immediate replacement identified — "
            "review the wider cryptographic system."
        )

    return (
        "Manual cryptographic review required — "
        "identify the algorithm, its purpose and its dependencies."
    )


# --------------------------------------------------
# 7. MAIN INVENTORY ANALYSIS FUNCTION
# --------------------------------------------------

def analyse_inventory(inventory):

    results = inventory.copy()

    required_columns = [
        "system_name",
        "algorithm",
        "key_size",
        "cryptographic_purpose",
        "data_sensitivity",
        "confidentiality_years",
        "exposure",
        "migration_complexity"
    ]

    if results.empty:

        empty_columns = [
            "quantum_status",
            "technical_reason",
            "risk_score",
            "risk_level",
            "hndl_exposure",
            "recommendation",
            "recommended_replacement",
            "risk_breakdown"
        ]

        for column in empty_columns:
            results[column] = pd.Series(dtype="object")

        return results

    missing = [
        column for column in required_columns
        if column not in results.columns
    ]

    if missing:
        raise ValueError(
            "Missing required inventory columns: "
            + ", ".join(missing)
        )

    # Classify algorithms
    classifications = results.apply(
        lambda row: classify_algorithm(
            row["algorithm"],
            row["key_size"]
        ),
        axis=1
    )

    results["quantum_status"] = [
        item[0] for item in classifications
    ]

    results["technical_reason"] = [
        item[1] for item in classifications
    ]

    # Calculate score breakdown
    results["risk_breakdown"] = results.apply(
        lambda row: explain_risk(
            row,
            row["quantum_status"]
        ),
        axis=1
    )

    # Calculate migration priority from the breakdown
    results["risk_score"] = results["risk_breakdown"].apply(
        lambda breakdown: min(
            sum(item["points"] for item in breakdown),
            100
        )
    )

    results["risk_level"] = results["risk_score"].apply(
        determine_risk_level
    )

    # Assess HNDL exposure
    results["hndl_exposure"] = results.apply(
        lambda row: determine_hndl_exposure(
            row,
            row["quantum_status"]
        ),
        axis=1
    )

    # Generate recommendations
    results["recommendation"] = results.apply(
        lambda row: generate_recommendation(
            row,
            row["quantum_status"]
        ),
        axis=1
    )

    # Recommend replacement technologies
    results["recommended_replacement"] = results.apply(
        recommend_replacement,
        axis=1
    )

    return results
