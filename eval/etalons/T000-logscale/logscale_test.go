// File: "logscale_test.go"

package logscale

import "testing"

func TestLogScaleConcept(t *testing.T) {
	// Проверить константы для возможности использования uint32 таблицы
	if LogScaleMaxK > 30 { // 30 для int32 + знак + запас
		t.Fatalf(
			"LogScaleMaxK=%d - too large for int32 arithmetic",
			LogScaleMaxK)
	}

	// Вывести таблицу LogScaleExp заполненную в init
	for i, m := range logScaleExp { // i=0...M-2
		t.Logf(
			"i=%d m=(exp2(i/%d)+%d)-(1<<%d)=%d",
			i+1, LogScaleM, LogScaleMaxK, LogScaleMaxK, m)
	}

	// Проверка концепции и корректность констант алгоритма
	set := make(map[int]int, LogScaleCodes) // value -> code
	prev := 0
	cnt := 0
	for code := 0; code < LogScaleCodes; code++ {
		if code <= LogScaleEnd {
			// Начальная прямолинейная зависимость: value=code
			t.Logf("[*] #%d value=size=%d step=%d", cnt, code, code-prev)
			set[code] = code
			cnt++
			prev = code
			continue
		}

		shifted := code + LogScaleShift
		k := shifted / LogScaleM // 4..MaxK
		i := shifted % LogScaleM // 0..M-1

		value := 1 << k
		if i != 0 {
			shift := LogScaleMaxK - k
			bias := uint32(1) << (shift - 1)
			value += int((logScaleExp[i-1] + bias) >> shift)
		}

		if _, ok := set[value]; ok { // этот код не должен выполняться
			t.Errorf(
				"[-] #%d code=%d value=%d k=%d i=%d step=%d",
				cnt, code, value, k, i, value-prev)
			continue
		}

		t.Logf(
			"[+] #%d code=%d value=%d k=%d i=%d step=%d e=%.2f%%",
			cnt, code, value, k, i, value-prev,
			float64((value-prev)*100)/float64(value))

		set[value] = code
		cnt++
		prev = value
	}

	if len(set) != cnt || len(logScaleExp) != LogScaleM-1 {
		t.Fatalf("len(set)=%d != codes=%d", len(set), cnt)
		t.Fatalf("len(logScaleExp)=%d != %d", len(logScaleExp), LogScaleM-1)
	}

	// Проверить инвариант #1:
	//
	//	LogScaleEncode(LogScaleDecode(code)) = code
	for code := 0; code < LogScaleCodes; code++ {
		value := LogScaleDecode(uint8(code))
		decode := LogScaleEncode(value)
		if code != int(decode) {
			t.Fatalf(
				"invariant #1 fail: code=%d -> value=%d -> decode=%d",
				code, value, decode)
		}
	}

	// Проверить инвариант #2 (может быть медленно, 16+ млн. значений):
	//
	//	LogScaleDecode(LogScaleEncode(value)) >= value
	for value := 0; value <= LogScaleMaxValue; value++ {
		code := LogScaleEncode(value)
		point := LogScaleDecode(uint8(code))
		if value > point {
			t.Fatalf(
				"invariant #2 fail: value=%d -> code=%d -> point=%d",
				value, code, point)
		}
	}

	// Проверить инвариант #3 (монотонность LogScaleDecode()):
	prev = -1
	for code := 0; code < LogScaleCodes; code++ {
		value := LogScaleDecode(uint8(code))
		if value <= prev {
			t.Fatalf(
				"invariant #3 fail: code=%d: value=%d <= prev=%d",
				code, value, prev)
		}
		prev = value
	}

	// Проверить краевые условия LogScaleEncode(value)
	// 1. value > LogScaleMaxValue
	if maxCode := LogScaleEncode(LogScaleMaxValue + 1); maxCode != LogScaleMaxCode {
		t.Fatalf(
			"LogScaleEncode(LogScaleMaxValue+1)=%d != maxCode=%d",
			maxCode, LogScaleMaxCode)
	}
	// 2. value < 0
	if minCode := LogScaleEncode(-1); minCode != 0 {
		t.Fatalf("LogScaleEncode(-1)=%d != 0", minCode)
	}
}

// Benchmark для оценки производительности
var code uint8
var value int

func BenchmarkLogScaleEncode(b *testing.B) {
	values := []int{
		0, 1, 10, 1023, 4097, 65535, 1048576,
		10485760, 1073741824, (1 << 24) - 1}

	for i := 0; i < b.N; i++ {
		code = LogScaleEncode(values[i%len(values)])
	}
}

func BenchmarkLogScaleDecode(b *testing.B) {
	codes := []uint8{0, 1, 10, 50, 90, 128, 150, 200, 250, 255}
	for i := 0; i < b.N; i++ {
		value = LogScaleDecode(codes[i%len(codes)])
	}
}

// EOF: "logscale_test.go"
