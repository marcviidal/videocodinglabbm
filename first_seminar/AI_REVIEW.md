AI_REVIEW.md: AI code review of the Mini-JPEG / DWT lab

AI used: Claude (Anthropic), chat interface.
Code reviewed: first_seminar.py: ColorTranslator, Codec8x8, DWT, the psnr helper and the exercise 8 / 9 scripts.

Prompt:
Give a code review and do unit tests for each class and method and make a table suggestion -> accepted/rejected -> why.
If the tests fail give an explanation if they failed because of you or the given code.

Return:

I'll check the environment and extract the classes so I can run the tests, since the script's top-level code runs on import.

I wrote test_codec.py with 73 tests covering every class and method. It runs without importing your script, because your script runs ffmpeg and file code at import time. Run it with CODEC_SRC=your_file.py python -m unittest -v test_codec.

Result in my sandbox: 61 passed, 5 failed, 7 skipped. PyWavelets isn't installed there and I had no network, so all 7 DWT tests were skipped. They are unverified until you run them.

Test failures: who is at fault
Failing test	Cause	Explanation
yuv_to_rgb output is clipped to 0–255	Your code	Y=235, U=16, V=240 gives R=433.7. The function never clips.
yuv_to_rgb(...).astype(np.uint8) doesn't wrap	Your code	Same cause: 433.7 becomes 177 in uint8. Your commented-out Task 3 code saves images this way, so saturated colours would come out corrupted.
Codec8x8.dct accepts uint8 blocks	Your code	block - 128 on a uint8 array wraps around: a flat block of 100 gives DC=+1824 instead of −224. Your pipeline avoids it by calling .astype(float) first, so it's a trap rather than a live bug.
psnr emits no warning on identical images	Your code	mse == 0 triggers a divide-by-zero RuntimeWarning. It still returns inf.
PSNR regex survives identical images	Your code	ffmpeg prints average:inf, and [\d.]+ can't match it, so .group(1) raises AttributeError.

I also made three mistakes of my own and fixed them:

A continuity test at quality 49.999 asserted the wrong thing.
A "sizes within 5%" test was too strict. Your 1.12 constant is tuned to Girasol, and on my synthetic image the JPEG and JPEG2000 sizes differ by 7.8%.
Some ResourceWarnings came from unclosed images in my resize tests.
Code review

What's correct (verified by tests):

The zigzag order matches the JPEG standard for all 64 positions.
The quantisation table scaling is right: q=50 gives the standard table, q=100 gives all ones, q=10 gives 80 for the first entry, and it never exceeds 255.
The DCT is orthonormal, so it preserves energy, and the round trip is exact.
The RLE round trip is exact, and the ex8 pipeline handles sizes that aren't multiples of 8.
My pipeline test also checks that your PSNR at quality 50 stays within 4 dB of Pillow's libjpeg, and it passes.

Problems, most important first:

yuv_to_rgb is unclipped (above), which is a data-corruption bug.
DWT odd-size images (not run here, from the pywt size formulas). With bior1.3, a 33-pixel side gives 19 coefficients, and idwt2 returns 34 pixels. decode doesn't crop back, so odd-sized images will come back one pixel too large.
DWT bands saved as uint8 (not run here). For a white image, LL reaches about 510, and detail bands are signed. astype(np.uint8) wraps both, so LL.png, LH.png and the others are visually wrong. Normalise or offset before saving.
Results comments in ex8. The FFmpeg PSNR values (52.53, 41.37, 31.51) are identical to your mini-JPEG PSNR values, and the "bytes" quoted (10712, 4061, 1550) match your RLE symbol counts. That looks like a copy-paste error, so please recheck it. "2.3kb" also contradicts the 1550 bytes.
Size comparison with FFmpeg is unfair. 3*symbols bytes is an assumption, and your codec has no Huffman coding, no DC differential coding and no EOB marker. The RLE also encodes runs of any value, whereas JPEG uses zero-runs only.
ex9 comment mismatch. It says "colour image", but the code does grayscale DWT and JPEG2000. YUV, h, w, _ and the gaussian_filter import are unused.
API design. The methods have no self or @staticmethod, so they only work when called on the class. DWT uses self, which is inconsistent. resize and zigzag don't belong in ColorTranslator. The names say YUV, but the maths is BT.601 limited-range YCbCr.
Smaller items. capture_output=True hides ffmpeg errors. The resize comment says "-2" but the code doesn't use it. np.round rounds halves to even, unlike JPEG. Script code runs at import with no __main__ guard. The comments mix Catalan, Spanish and English.

Suggestion table
| # | Suggestion | Verdict | Why |
|---|------------|---------|-----|
| 1 | Clip `yuv_to_rgb` output to [0,255] | **Accepted** | Tests confirm the overflow (R=433.7 becomes 177 after `astype(np.uint8)`). |
| 2 | Cast to float in `Codec8x8.dct` (`np.asarray(block, float) - 128`) | **Accepted** | Tests confirm uint8 wraparound (flat block of 100 gives DC=+1824 instead of −224). |
| 3 | Handle `mse == 0` in `psnr` | **Accepted** | Raises a divide-by-zero warning and returns `inf`, which breaks downstream parsing. |
| 4 | Make the PSNR regex accept `inf` (`average:(\S+)` then `float`) | **Accepted** | Test confirms the AttributeError on `average:inf`. |
| 5 | Crop `DWT.decode` to the original shape | **Accepted (unverified)** | Derived from pywt size formulas (33 px gives 34 px back). The test was skipped because pywt wasn't installed in my sandbox, so please run it. |
| 6 | Normalise DWT bands before `astype(uint8)` | **Accepted (unverified)** | LL exceeds 255 and detail bands are negative, so saving wraps. Not run here for the same reason as above. |
| 7 | Recheck the ex8 FFmpeg result comments | **Accepted** | The PSNR values duplicate the mini-JPEG ones, the "bytes" match the RLE symbol counts, and "2.3kb" contradicts 1550 bytes. |
| 8 | Add `@staticmethod` or use a module-level API | **Accepted** | Calling the methods on an instance currently fails. |
| 9 | Wrap script code in `if __name__ == "__main__":` | **Accepted** | Makes the module importable and testable. |
| 10 | Move `resize` and `zigzag` out of `ColorTranslator` | **Accepted (low priority)** | Cleaner design, no functional effect. |
| 11 | Show ffmpeg stderr on failure | **Accepted** | `capture_output=True` hides errors. |
| 12 | Replace the `1.12` constant with a search over `layer_rates` | **Accepted** | The constant is tuned to Girasol; on a synthetic image the sizes differed by 7.8%. |
| 13 | Fix the ex9 comment (it says colour, the code is grayscale) and remove unused `YUV`, `h, w, _` and `gaussian_filter` | **Accepted** | Misleading comment and dead code. |
| 14 | Unify the comment language (Catalan, Spanish and English are mixed) | **Accepted (low priority)** | Readability only. |
| 15 | Change the zigzag order | **Rejected** | Already matches the JPEG standard for all 64 positions. |
| 16 | Change the quantisation formula or the `<50` branch | **Rejected** | Correct IJG scaling; q=50 gives the standard table and there is no jump at 50. |
| 17 | Use DCT type 2 consistently in `dct` and `idct` | **Rejected** | Type 2 is already the default, so behaviour is identical. |
| 18 | Replace ffmpeg with Pillow or numpy for grayscale and resize | **Rejected** | The exercises appear to require FFmpeg. |
| 19 | Replace `np.round` with round-half-away-from-zero | **Rejected** | Matches JPEG more closely but is invisible in the results. |
| 20 | Vectorise the 8×8 block loops | **Rejected** | Faster, but harder to follow in a learning exercise. |
| 21 | Add Huffman, EOB and DC-delta coding so the size comparison with FFmpeg is fair | **Rejected** | Out of scope; just state that the comparison is approximate. |