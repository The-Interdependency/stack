#include <stdint.h>
#include <stdbool.h>

struct Reading {
    uint64_t low;
    uint64_t high;
    bool enabled;
};

bool solve(struct Reading reading, uint64_t probe)
{
    return reading.enabled && reading.low <= probe && probe < reading.high;
}
