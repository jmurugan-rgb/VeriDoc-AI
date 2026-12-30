"""Generate deterministic quality variations of the two synthetic samples."""
from pathlib import Path
import cv2
import numpy as np


def main():
    folder = Path("research_dataset")
    folder.mkdir(exist_ok=True)
    rng = np.random.default_rng(42)
    for name in ("bank_statement", "salary_certificate"):
        image = cv2.imread(f"samples/{name}.png")
        if image is None:
            raise FileNotFoundError("Run python generate_samples.py first.")
        h, w = image.shape[:2]
        matrix = cv2.getRotationMatrix2D((w//2, h//2), 7, 1)
        small = cv2.resize(image, (w//4,h//4), interpolation=cv2.INTER_AREA)
        variants = {
            "clean": image,
            "blurred": cv2.GaussianBlur(image,(15,15),4),
            "rotated": cv2.warpAffine(image,matrix,(w,h),borderValue=(255,255,255)),
            "low_resolution": cv2.resize(small,(w,h)),
            "noisy": np.clip(image.astype(np.float32)+rng.normal(0,35,image.shape),0,255).astype(np.uint8),
            "low_contrast": cv2.convertScaleAbs(image,alpha=0.3,beta=165)
        }
        for label, pixels in variants.items():
            path = folder / f"{name}_{label}.png"
            if not cv2.imwrite(str(path), pixels):
                raise IOError(path)
            print(path)


if __name__ == "__main__":
    main()
