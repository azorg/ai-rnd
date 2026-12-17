// Package logscale implements compact logarithmic encoding of values in the
// range 0..2^24 into one byte (0..255) and decoding back with rounding up.
//
// The working path is purely integer based: it uses no floating point and no
// large lookup tables. A tiny fixed mantissa table (12 or 13 entries) provides
// the grid shape inside an octave.
package logscale

const (
	// maxValue is the largest value representable by a code (2^24).
	maxValue = 1 << 24

	// linearExactEnd is the end of the initial linear segment. For
	// 0 <= v <= linearExactEnd both Encode(v) == v and Decode(v) == v.
	linearExactEnd = 21

	// mantissaBits is the fixed-point scale of the mantissa tables.
	mantissaBits = 16
)

// mantissa tables contain round(2^(j/m) * 2^mantissaBits) for m=11 and m=12.
// The first entry is exactly 2^mantissaBits and the last is 2^(mantissaBits+1),
// so scaling by a power of two preserves exact octave endpoints.
//
// These tables are read-only package data; no code mutates them.
var (
	// mant11 is used for the single octave 16..32 (11 intervals).
	mant11 = [...]uint32{
		65536, 69799, 74338, 79173, 84323, 89807,
		95648, 101870, 108495, 115552, 123068, 131072,
	}

	// mant12 is used for every octave from 2^5 through 2^24
	// (12 intervals per octave).
	mant12 = [...]uint32{
		65536, 69433, 73562, 77936, 82570, 87480, 92682,
		98193, 104032, 110218, 116772, 123715, 131072,
	}
)

// Decode converts a code in 0..255 to a value in 0..2^24.
//
// The resulting grid is strictly increasing. It starts linearly (Decode(c) == c
// for c = 0..21), includes every exact power of two 2^N for N = 0..24, and ends
// at Decode(255) == 2^24.
func Decode(code uint8) int {
	c := int(code)

	// Linear segment: codes 0..21 decode to the exact same integers.
	if c <= linearExactEnd {
		return c
	}

	// Octave 16..32 with 11 intervals (endpoints 16 and 32).
	if c <= 27 {
		j := c - 16
		return int((uint64(mant11[j]) << 4) >> mantissaBits)
	}

	// Octaves 2^k..2^(k+1) for k = 5..23, 12 intervals per octave.
	// Code 27 is value 32 (2^5); code 255 is value 2^24 (j=0 of k=24,
	// which is the endpoint of octave k=23).
	pos := c - 27
	k := 5 + pos/12
	j := pos % 12
	return int((uint64(mant12[j]) << uint(k)) >> mantissaBits)
}

// Encode converts value to a code in 0..255.
//
// Values below 0 are clamped to 0; values above 2^24 are clamped to 255.
// For every v in 0..2^24 the result is the smallest code c such that
// Decode(c) >= v, so Decode(Encode(v)) >= v (rounding up). On the initial
// linear segment (0..21) the round trip is exact. Outside it, the reconstructed
// value is the next grid point at or above v.
func Encode(value int) uint8 {
	if value <= 0 {
		return 0
	}
	if value > maxValue {
		return 255
	}

	// Bounded binary search over the 256 codes (at most 8 iterations).
	lo, hi := 0, 255
	for lo < hi {
		mid := lo + (hi-lo)/2
		if Decode(uint8(mid)) >= value {
			hi = mid
		} else {
			lo = mid + 1
		}
	}
	return uint8(lo)
}
