// File: "logscale.go"
//
// История изменений:
//  2026.05.29: первичная идея и реализация
//  2026.05.30: исправлена ошибка с возвратом MaxCode, оформлен пакет
//  2026.05.31: небольшая оптимизация LogScaleEncode

package logscale

import (
	"log"
	"math"
	//"math/bits"
)

// Постоянные алгоритма логарифмического масштабирования
// чисел (размер буфера, таймаут) для их представления в форме
// 8-ми битных кодов.
//
// Данные константы являются частью протокола (контракта),
// потому экспортируются модулем.
//
// Масштабируемые числа представляются в форме:
//
// 1. Для первых кодов от 0 до End включительно: value = code
//
// 2. Для кодов больше End:
//
//	shifted := code + Shift
//	k := shifted / M       // целая часть степени (k = 4..24)
//	i := shifted % M       // дробная часть (i = 0..11)
//	value = 2^k * (1 + f(i)) = 2^(k + i/12)
//
// Диапазон значений: [0..2^24] (до 16,777,216).
// Динамический диапазон: 24 бита + одно значение (144 dB) упаковано в 8 бит.
//
// Алгоритм получил название "музыкальное уплотнение" в связи с тем,
// что значение M=12 (число полутонов в октаве).
// Алгоритм синтезирован в процессе эвристического поиска и проверен
// эмпирическим путем.
// Целью было получить максимально широкий динамический диапазон
// значений на логарифмической шкале для упаковки кодов ровно в 1 байт.
// Первые несколько значений от 0 до End представляются как
// прямолинейная зависимость, т.е. для представления совсем малых
// значений нет потери точности. Для больших значений максимальные
// потери точности составят не более 6%.
const (
	LogScaleM       = 12  // число промежуточных значений на октаву
	LogScaleMaxK    = 24  // максимальный размер в октавах (MaxValue=exp2(MaxK))
	LogScaleEnd     = 19  // максимальное прямолинейное значение (value=code)
	LogScaleShift   = 33  // сдвиг кода при переходе от линейной части к экспоненциальной
	LogScaleMaxCode = 255 // максимальное значение кода для uint8 (MaxUint8)
	LogScaleCodes   = 256 // число используемых кодовых комбинаций (MaxUint8 + 1)

	// Максимальное кодируемое/декодируемое значение (2^24)
	LogScaleMaxValue = 1 << LogScaleMaxK
)

// Отладочная печать в журнал на время отладки алгоритма
const debug = false

// Целочисленная таблица exp2(i/M+MaxK) для i=1..M-1 (всего M-1 значений)
//
// Может быть заполнена без FPU:
//
//	var logScaleExp = [...]uint32{
//		997625, 2054572, 3174369, 4360752,
//		5617681, 6949350, 8360205, 9854954,
//		11438586, 13116384, 14893950}
var logScaleExp [LogScaleM - 1]uint32

// init инициализирует таблицу LogScaleExp
func init() {
	for i := 1; i < LogScaleM; i++ { // 1...M-1
		m := uint(math.Round(math.Exp2(float64(i)/LogScaleM + LogScaleMaxK)))
		m -= 1 << LogScaleMaxK
		logScaleExp[i-1] = uint32(m)
	}
}

// LogScaleDecode преобразует код из диапазона
// [0..255] к величине в диапазоне [0..LogScaleMaxValue]
// Функция обеспечивает монотонность преобразования.
func LogScaleDecode(code uint8) int {
	if code <= LogScaleEnd {
		return int(code) // прямолинейное декодирование на начальном участке
	}

	// Выделить из кода (code) целую (k) и дробную часть степени (i)
	shifted := int(code) + LogScaleShift
	k := shifted / LogScaleM // 4..MaxK
	i := shifted % LogScaleM // 0..M-1

	// Вычислить value = round(exp2(k + i/M):
	//
	//   exp2(k + i/M) = 2^k * 2^(i/M)
	//                 = 2^k * (1 + (2^(i/M + MaxK) - 2^MaxK) / 2^MaxK)
	//                 = 2^k + logScaleExp[i-1] * 2^k / 2^MaxK =
	//                 = 2^k + logScaleExp[i-1] / 2^(MaxK - k)
	//
	// Деление на 2^(MaxK - k) осуществляется путем арифметического
	// сдвига на shift = MaxK - k вправо.
	//
	// bias = 1 << (shift-1) обеспечивает округление при делении
	// на 2^shift до ближайшего целого.
	value := 1 << k
	if i != 0 {
		shift := LogScaleMaxK - k
		bias := uint32(1) << (shift - 1)
		value += int((logScaleExp[i-1] + bias) >> shift)
	}
	return value
}

// LogScaleEncode преобразует величину из диапазона
// [0..(LogScaleMaxValue] в код в диапазоне [0..255].
//
// Функция осуществляет логарифмическое сжатие 24 битных без знаковых
// величин в 8 битный код.
//
// Реализация использует только целочисленную арифметику
// и подходит для embedded-систем без FPU.
//
// Для value <= LogScaleEnd: точное представление (код = значение).
// Для больших значений: поиск ближайшего кода в правой окрестности
// оценённого показателя степени (не более 12 кандидатов).
// Ошибка не превышает 6% для экспоненциальной зоны.
//
// LogScaleEncode и LogScaleDecode гарантируют инварианты:
// 1. LogScaleEncode(LogScaleDecode(code)) = code
// 2. LogScaleDecode(LogScaleEncode(value)) >= value
// 3. LogScaleDecode(code + 1) > LogScaleDecode(code)
//
// Это важно для выбора размеров буферов и таймаутов
// по принципу "не меньше запрошенного".
func LogScaleEncode(value int) uint8 {
	// Краевые случаи
	if value <= 0 {
		return 0 // минимальный восьми битный код
	}
	if value <= LogScaleEnd {
		return uint8(value) // прямолинейное кодирование на начальном участке
	}
	if value >= LogScaleMaxValue {
		return LogScaleMaxCode // максимальный восьми битный код (255)
	}

	// Оценка октавы k=floor(log2(value)).
	// Эквивалентно: k = int(math.Floor(math.Log2(float64(value))))
	// Возможны варианты:
	//
	//	k := bits.Len32(uint32(value)) - 1 // стандартная библиотека Go (чуть быстрее)
	//	k := ilog2(uint32(value))          // кастомная реализация для embeded
	//
	//  Для кода на C с использованием GCC/Clang можно использовать
	//	k = 31 - __builtin_clz() // на ARM clz - одна инструкция
	//
	//  Ну и если нужен быстрый и детерминированный переносимый алгоритм -
	//  посмотрите в сторону алгоритма Де Брейна с небольшой таблицей
	//
	//k := bits.Len32(uint32(value)) - 1
	k := ilog2(uint32(value))

	code := k*LogScaleM - LogScaleShift // минимальный код для данной октавы
	base := int(1) << k                 // первое значение в октаве

	if base >= value {
		if debug {
			log.Printf(
				"=> value=%d k=ilog2(value)=%d code=%d i=0 base=%d",
				value, k, code, base)
		}
		return uint8(code)
	}

	// Перебор 11 оставшихся полутонов из 12 для данной октавы
	shift := LogScaleMaxK - k        // сдвиг для значений logScaleExp
	bias := uint32(1) << (shift - 1) // слагаемое для округления

	ix := 0 // начальный индекс в таблице logScaleExp
	if code < LogScaleEnd {
		// Пропустить значения ix попадающие в зону линейности
		ix = LogScaleEnd - code
	}

	for { // ix=0..M-1
		offset := int((logScaleExp[ix] + bias) >> shift)
		if base+offset >= value {
			break // смещение в октаве найдено
		}
		if ix++; ix >= LogScaleM-1 {
			break // переход на октаву выше
		}
	} // for

	code += ix + 1

	if debug {
		log.Printf(
			"=> value=%d k=ilog2(value)=%d code=%d i=%d base=%d",
			value, k, code, ix+1, base)
	}
	return uint8(code)
}

// ilog2 возвращает floor(log2(x)) для x > 0.
// Реализована через бинарный поиск по битам,
// без циклов и зависимостей от math/bits.
//
// Примеры:
//
//	ilog2(1)    = 0   // 2^0 = 1
//	ilog2(7)    = 2   // 2^2 = 4 <= 7 < 8 = 2^3
//	ilog2(1024) = 10  // 2^10 = 1024
func ilog2(x uint32) (n int) {
	//if x == 0 {
	//	return 0
	//}
	if x >= 1<<16 {
		x >>= 16
		n += 16
	}
	if x >= 1<<8 {
		x >>= 8
		n += 8
	}
	if x >= 1<<4 {
		x >>= 4
		n += 4
	}
	if x >= 1<<2 {
		x >>= 2
		n += 2
	}
	if x >= 1<<1 {
		n += 1
	}
	return // n
}

// EOF: "logscale.go"
