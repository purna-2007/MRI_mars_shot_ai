"""Conservative pixel-quality checks for uploaded images."""

import numpy as np

MIN_IMAGE_SIDE = 128
MIN_CONTRAST_STD = 10.0
MIN_SHARPNESS_VARIANCE = 80.0
WARN_SHARPNESS_VARIANCE = 250.0


def assess_image_quality(image):
    width, height = image.size
    checks = []
    blockers = []

    if min(width, height) < MIN_IMAGE_SIDE:
        message = (
            f"Image is {width} x {height}; both sides must be at least "
            f"{MIN_IMAGE_SIDE} pixels."
        )
        checks.append({"label": "Dimensions", "status": "failed", "message": message})
        blockers.append(message)
    else:
        checks.append(
            {
                "label": "Dimensions",
                "status": "passed",
                "message": f"{width} x {height} pixels.",
            }
        )

    gray = np.asarray(image.convert("L").resize((128, 128)), dtype=np.float32)
    contrast_std = float(gray.std())
    if contrast_std < MIN_CONTRAST_STD:
        message = "Image has very low contrast and may be blank or unusable."
        checks.append({"label": "Contrast", "status": "failed", "message": message})
        blockers.append(message)
    else:
        checks.append(
            {
                "label": "Contrast",
                "status": "passed",
                "message": "No extremely low-contrast or blank-image pattern detected.",
            }
        )

    center = gray[1:-1, 1:-1]
    laplacian = (
        gray[:-2, 1:-1]
        + gray[2:, 1:-1]
        + gray[1:-1, :-2]
        + gray[1:-1, 2:]
        - 4 * center
    )
    sharpness_variance = float(laplacian.var())
    warnings = []
    if sharpness_variance < MIN_SHARPNESS_VARIANCE:
        message = "Strong blur or loss of image detail detected."
        checks.append({"label": "Sharpness", "status": "failed", "message": message})
        blockers.append(message)
    elif sharpness_variance < WARN_SHARPNESS_VARIANCE:
        message = "Possible blur detected; inspect the original image before proceeding."
        checks.append({"label": "Sharpness", "status": "warning", "message": message})
        warnings.append(message)
    else:
        checks.append(
            {
                "label": "Sharpness",
                "status": "passed",
                "message": "No strong blur pattern detected by this basic screen.",
            }
        )

    modality_message = (
        "Image checks cannot verify that this file is a brain MRI. Confirm the "
        "image type yourself; this is not an MRI-authenticity detector."
    )
    checks.append(
        {
            "label": "MRI type",
            "status": "not_verified",
            "message": modality_message,
        }
    )

    return {
        "status": (
            "rejected"
            if blockers
            else "warning"
            if warnings
            else "passed_with_caution"
        ),
        "classification_allowed": not blockers,
        "checks": checks,
        "warnings": warnings,
        "notice": modality_message,
    }
