import numpy as np
from app.core.logging import logger


def calculate_regularized_covariance(
    return_matrix: np.ndarray,
    lambda_reg: float = 1e-8,
) -> np.ndarray:
    """
    Compute regularized sample covariance matrix with diagonal loading
    and eigenvalue clipping to guarantee positive semi-definiteness (PSD).
    
    Args:
        return_matrix: 2D array of shape (T, N) where T is observations, N is assets.
        lambda_reg: Regularization parameter for diagonal loading.
    
    Returns:
        Regularized N x N covariance matrix.
    """
    if return_matrix is None or return_matrix.size == 0:
        return np.eye(1)

    T, N = return_matrix.shape
    if N == 1:
        var = float(np.var(return_matrix, ddof=1)) if T > 1 else 1e-4
        return np.array([[max(var, 1e-6)]])

    # Sample covariance
    cov = np.cov(return_matrix, rowvar=False)
    if not np.all(np.isfinite(cov)):
        cov = np.nan_to_num(cov, nan=0.0, posinf=1e-4, neginf=-1e-4)

    # 1. Diagonal loading: Sigma_reg = Sigma + lambda * I
    cov_reg = cov + lambda_reg * np.eye(N)

    # 2. Symmetrize
    cov_sym = 0.5 * (cov_reg + cov_reg.T)

    # 3. Spectral decomposition to guarantee Positive Semi-Definiteness (PSD)
    try:
        eigenvalues, eigenvectors = np.linalg.eigh(cov_sym)
        # Clip any non-positive or near-zero eigenvalues
        min_eigenval = 1e-7
        clipped_eigenvalues = np.maximum(eigenvalues, min_eigenval)
        cov_psd = eigenvectors @ np.diag(clipped_eigenvalues) @ eigenvectors.T
        return 0.5 * (cov_psd + cov_psd.T)
    except np.linalg.LinAlgError as e:
        logger.warning("covariance_linalg_fallback", error=str(e))
        return np.eye(N) * 1e-4
