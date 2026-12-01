package finance

// validReportKind is the closed set shared by report queries and export creation.
// Do not normalize spelling: the exact kind is part of immutable export filters
// and signed cursor bindings.
func validReportKind(kind string) bool {
	switch kind {
	case "incurred", "cash", "forecast", "amortization":
		return true
	default:
		return false
	}
}

// Only export history permits an omitted kind, meaning all authorized kinds.
func validReportKindFilter(kind string) bool {
	return kind == "" || validReportKind(kind)
}
