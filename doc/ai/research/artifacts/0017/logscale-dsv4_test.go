package logscale_test

import (
	"testing"

	"logscale"
)

const (
	maxValue       = 1 << 24
	linearExactEnd = 21
)

func TestTableExamples(t *testing.T) {
	tests := []struct {
		value      int
		wantCode   uint8
		wantDecode int
	}{
		{0, 0, 0},
		{1, 1, 1},
		{2, 2, 2},
		{7, 7, 7},
		{8, 8, 8},
		{16, 16, 16},
		{21, 21, 21},     // E: end of exact linear segment
		{22, 22, 23},     // E+1: first rounded-up value
		{23, 22, 23},     // same code as 22
		{24, 23, 24},     // next grid point
		{31, 27, 32},     // below 2^5
		{32, 27, 32},     // 2^5
		{33, 28, 33},     // above 2^5
		{63, 39, 64},     // below 2^6
		{64, 39, 64},     // 2^6
		{65, 40, 67},     // just above 2^6
		{1024, 87, 1024}, // 2^10
		{maxValue - 1, 255, maxValue},
		{maxValue, 255, maxValue},
	}
	for _, tt := range tests {
		if got := logscale.Encode(tt.value); got != tt.wantCode {
			t.Errorf("Encode(%d) = %d, want %d", tt.value, got, tt.wantCode)
		}
		if got := logscale.Decode(tt.wantCode); got != tt.wantDecode {
			t.Errorf("Decode(%d) = %d, want %d", tt.wantCode, got, tt.wantDecode)
		}
	}
}

func TestClamping(t *testing.T) {
	negatives := []int{-1, -2, -1000, -maxValue}
	for _, v := range negatives {
		if got := logscale.Encode(v); got != 0 {
			t.Errorf("Encode(%d) = %d, want 0", v, got)
		}
	}
	if got := logscale.Decode(0); got != 0 {
		t.Errorf("Decode(0) = %d, want 0", got)
	}

	tooLarge := []int{maxValue + 1, maxValue + 1000, int(^uint(0) >> 1)}
	for _, v := range tooLarge {
		if got := logscale.Encode(v); got != 255 {
			t.Errorf("Encode(%d) = %d, want 255", v, got)
		}
	}
	if got := logscale.Decode(255); got != maxValue {
		t.Errorf("Decode(255) = %d, want %d", got, maxValue)
	}
	if got := logscale.Encode(maxValue); got != 255 {
		t.Errorf("Encode(maxValue) = %d, want 255", got)
	}
}

func TestLinearSegment(t *testing.T) {
	for v := 0; v <= linearExactEnd; v++ {
		code := logscale.Encode(v)
		if int(code) != v {
			t.Fatalf("Encode(%d) = %d, want %d on linear segment", v, code, v)
		}
		if got := logscale.Decode(code); got != v {
			t.Fatalf("Decode(Encode(%d)) = %d, want %d", v, got, v)
		}
		if got := logscale.Decode(uint8(v)); got != v {
			t.Fatalf("Decode(%d) = %d, want %d on linear segment", v, got, v)
		}
	}

	// Just past the documented linear segment the downward/upward rounding
	// behavior is observable.
	if got := logscale.Encode(linearExactEnd + 1); got != uint8(linearExactEnd+1) {
		t.Fatalf("Encode(%d) = %d, want %d", linearExactEnd+1, got, linearExactEnd+1)
	}
	if got := logscale.Decode(linearExactEnd + 1); got != linearExactEnd+2 {
		t.Fatalf("Decode(%d) = %d, want %d", linearExactEnd+1, got, linearExactEnd+2)
	}
}

func TestDecodeRangeAndStrictlyIncreasing(t *testing.T) {
	prev := -1
	for c := 0; c <= 255; c++ {
		d := logscale.Decode(uint8(c))
		if d < 0 || d > maxValue {
			t.Fatalf("Decode(%d) = %d outside [0, %d]", c, d, maxValue)
		}
		if d <= prev {
			t.Fatalf("Decode is not strictly increasing at code %d: %d <= %d", c, d, prev)
		}
		prev = d
	}
	if got := logscale.Decode(0); got != 0 {
		t.Fatalf("Decode(0) = %d, want 0", got)
	}
	if got := logscale.Decode(255); got != maxValue {
		t.Fatalf("Decode(255) = %d, want %d", got, maxValue)
	}
}

func TestNoDeadCodes(t *testing.T) {
	for c := 0; c <= 255; c++ {
		d := logscale.Decode(uint8(c))
		if got := logscale.Encode(d); got != uint8(c) {
			t.Fatalf("Encode(Decode(%d)) = Encode(%d) = %d, want %d", c, d, got, c)
		}
	}
}

func TestPowersOfTwoExact(t *testing.T) {
	seen := make(map[int]uint8, 25)
	for n := 0; n <= 24; n++ {
		v := 1 << n
		code := logscale.Encode(v)
		if got := logscale.Decode(code); got != v {
			t.Errorf("Decode(Encode(2^%d)) = %d, want %d", n, got, v)
		}
		if prev, ok := seen[v]; ok && prev != code {
			t.Errorf("power 2^%d has conflicting codes %d and %d", n, prev, code)
		}
		seen[v] = code

		// Values directly around each power must be monotone and round up.
		if n > 0 {
			below := v - 1
			belowCode := logscale.Encode(below)
			if belowCode > code {
				t.Errorf("Encode(2^%d-1)=%d > Encode(2^%d)=%d", n, belowCode, n, code)
			}
			if got := logscale.Decode(belowCode); got < below {
				t.Errorf("Decode(Encode(2^%d-1)) = %d < %d", n, got, below)
			}
		}
		if n < 24 {
			above := v + 1
			aboveCode := logscale.Encode(above)
			if aboveCode < code {
				t.Errorf("Encode(2^%d+1)=%d < Encode(2^%d)=%d", n, aboveCode, n, code)
			}
			if got := logscale.Decode(aboveCode); got < above {
				t.Errorf("Decode(Encode(2^%d+1)) = %d < %d", n, got, above)
			}
		}
	}
}

func TestEpsGrid(t *testing.T) {
	// eps_grid = max over codes with Decode(c-1) >= 1024 of
	// (Decode(c)-Decode(c-1))/Decode(c-1) <= 0.065 = 13/200.
	// Use exact integer arithmetic: 200*(b-a) <= 13*a.
	for c := 1; c <= 255; c++ {
		a := logscale.Decode(uint8(c - 1))
		b := logscale.Decode(uint8(c))
		if a >= 1024 && 200*(b-a) > 13*a {
			t.Fatalf("eps_grid exceeded at c=%d: a=%d b=%d (diff/a=%d/200)", c, a, b, 200*(b-a)/a)
		}
	}
}

func TestExhaustiveContract(t *testing.T) {
	if testing.Short() {
		t.Skip("skipping exhaustive 0..2^24 check in short mode")
	}

	var (
		prevCode   uint8
		maxNum     int64
		maxDen     int64
		maxUpCode  uint8
		maxUpValue int
		maxUpDec   int
	)

	for v := 0; v <= maxValue; v++ {
		code := logscale.Encode(v)

		// Monotonicity: v1 < v2 => Encode(v1) <= Encode(v2).
		if v > 0 && code < prevCode {
			t.Fatalf("monotonicity violated at v=%d: Encode=%d < previous=%d", v, code, prevCode)
		}
		prevCode = code

		if code > 255 {
			t.Fatalf("Encode(%d) returned out-of-range code %d", v, code)
		}

		dec := logscale.Decode(code)
		if dec < v {
			t.Fatalf("rounding up violated at v=%d: Encode=%d Decode=%d", v, code, dec)
		}
		if dec > maxValue {
			t.Fatalf("Decode(%d)=%d exceeds %d", code, dec, maxValue)
		}

		// eps_up <= 6.5%: 200*(dec-v) <= 13*v.
		diff := int64(dec - v)
		if 200*diff > 13*int64(v) {
			t.Fatalf("eps_up exceeded at v=%d: Encode=%d Decode=%d", v, code, dec)
		}

		// Track maximum relative overshoot with cross multiplication.
		if v > 0 && (maxDen == 0 || diff*maxDen > maxNum*int64(v)) {
			maxNum = diff
			maxDen = int64(v)
			maxUpCode = code
			maxUpValue = v
			maxUpDec = dec
		}
	}

	if maxDen != 0 {
		t.Logf("max eps_up observed: %d/%d = %.6f%% (v=%d code=%d decode=%d)",
			maxNum, maxDen, 100*float64(maxNum)/float64(maxDen),
			maxUpValue, maxUpCode, maxUpDec)
	}
}

func TestGridObservations(t *testing.T) {
	// Report the maximum grid step above the 1024 threshold.
	var (
		maxNum int64
		maxDen int64
		atCode int
	)
	for c := 1; c <= 255; c++ {
		a := logscale.Decode(uint8(c - 1))
		b := logscale.Decode(uint8(c))
		if a < 1024 {
			continue
		}
		num := int64(b - a)
		den := int64(a)
		if maxDen == 0 || num*maxDen > maxNum*den {
			maxNum, maxDen, atCode = num, den, c
		}
	}
	if maxDen == 0 {
		t.Fatal("no grid steps above 1024")
	}
	t.Logf("max eps_grid observed: %d/%d = %.6f%% at c=%d",
		maxNum, maxDen, 100*float64(maxNum)/float64(maxDen), atCode)

	// Linear boundary and linear-to-log transition observation.
	t.Logf("linear exact segment: 0..%d; first loss at %d -> %d (code %d)",
		linearExactEnd, linearExactEnd+1,
		logscale.Decode(logscale.Encode(linearExactEnd+1)),
		logscale.Encode(linearExactEnd+1))
}

func TestDeterminismAndOrderIndependence(t *testing.T) {
	values := make([]int, 0, 512)
	for v := 0; v <= maxValue; v += 32768 {
		values = append(values, v)
	}
	values = append(values, 0, 1, 21, 22, 31, 32, 1023, 1024, maxValue-1, maxValue)
	codes := make([]uint8, 256)
	for c := range codes {
		codes[c] = uint8(c)
	}

	type result struct {
		value int
		code  uint8
		dec   int
	}
	first := make([]result, len(values))
	for i, v := range values {
		c := logscale.Encode(v)
		first[i] = result{v, c, logscale.Decode(c)}
	}
	// Call in reverse order and also interleave Decode calls; results must
	// not depend on call history.
	for i := len(values) - 1; i >= 0; i-- {
		v := values[i]
		_ = logscale.Decode(codes[i%len(codes)])
		c := logscale.Encode(v)
		dec := logscale.Decode(c)
		if c != first[i].code || dec != first[i].dec {
			t.Fatalf("nondeterministic result for v=%d: got (%d,%d), want (%d,%d)",
				v, c, dec, first[i].code, first[i].dec)
		}
	}
}

var (
	sinkUint8 uint8
	sinkInt   int
)

func BenchmarkEncode(b *testing.B) {
	values := [...]int{
		0, 1, 7, 16, 21, 22, 23, 31, 32, 63, 64, 127, 128,
		1023, 1024, 4095, 4096, 65535, 65536, 1 << 20, 1<<24 - 1, 1 << 24,
	}
	b.ReportAllocs()
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		sinkUint8 = logscale.Encode(values[i%len(values)])
	}
}

func BenchmarkDecode(b *testing.B) {
	b.ReportAllocs()
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		sinkInt = logscale.Decode(uint8(i))
	}
}
