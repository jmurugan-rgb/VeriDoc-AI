# How does image quality affect financial field extraction?

A pilot compared Tesseract with Gemini 3.1 Flash-Lite on one synthetic statement and salary certificate. Both pipelines used the same final parser. Each condition was measured once per method. See the [recorded measurements](../pilot_results.csv).

| Condition | Local correct | Gemini correct | Local seconds | Gemini seconds |
|---|---:|---:|---:|---:|
| Clean | 11 | 11 | 1.86 | 5.53 |
| Blur | 0 | 11 | 2.33 | 5.14 |
| Rotation | 7 | 11 | 1.74 | 4.27 |
| Low resolution | 6 | 11 | 1.89 | 4.52 |
| Noise | 11 | 11 | 2.14 | 12.07 |
| Low contrast | 11 | 11 | 1.84 | 4.05 |

## Method

Each input started as a 200 dpi PNG. Independent transformations used Gaussian blur (15 by 15, sigma 4), 7° rotation, quarter-size downsampling followed by resizing, Gaussian noise (standard deviation 35, seed 42) or reduced contrast (scale 0.3, offset 165). Eight statement fields and three certificate fields were compared with known values. Missing fields counted as errors. Times include verification and, for Gemini, network latency.

## Observations

OCR read one rotated employee name as Alex Jonnson. Both salaries were readable, but the name mismatch prevented an unsafe comparison. On the low-resolution statement, a misplaced decimal point made the deposit unreadable to the currency parser. These failures show how both transcription and parsing affect the final score.

The original Windows run used Tesseract 5.5.3. A separate local rerun with Python 3.12.16 and Tesseract 5.5.0 scored 4/11 on rotation and 43/66 overall. Regenerated images and environments can differ. The cause of this difference was not isolated.

## Next experiments

Use more layouts, varied amounts, matched and mismatched pairs, and repeated timings. Evaluate the hybrid policy separately with false alerts, missed errors, cost and latency. This pilot cannot establish real-world accuracy or cost savings.
