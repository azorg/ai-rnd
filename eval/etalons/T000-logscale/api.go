package logscale

// Encode — обёртка контракта T-000 над LogScaleEncode (имя из cnet).
func Encode(value int) uint8 { return LogScaleEncode(value) }

// Decode — обёртка контракта T-000 над LogScaleDecode (имя из cnet).
func Decode(code uint8) int { return LogScaleDecode(code) }
