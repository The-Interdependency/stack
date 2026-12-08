#include <cstdint>
#include <vector>

namespace ordered_functions {

// The result preserves both input order and duplicates.
bool keep(std::uint64_t value, std::uint64_t minimum, bool enabled) {
    return enabled && value >= minimum;
}

std::vector<std::uint64_t> solve(std::vector<std::uint64_t> values,
                                 std::uint64_t minimum, bool enabled) {
    std::vector<std::uint64_t> selected = {};
    for (auto value : values) {
        if (ordered_functions::keep(value, minimum, enabled)) {
            selected.push_back(value);
        }
    }
    return selected;
}

}
using ordered_functions::solve;
