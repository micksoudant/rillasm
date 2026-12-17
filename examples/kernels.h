#include <stdint.h>
uint32_t rill_dot(const uint32_t *restrict v_a, const uint32_t *restrict v_b, uint64_t count);
void rill_mix(uint32_t *restrict v_out, const uint32_t *restrict v_a, const uint32_t *restrict v_b, uint32_t v_gain, uint64_t count);
uint32_t rill_distance(const uint32_t *restrict v_a, const uint32_t *restrict v_b, uint64_t count);
uint32_t rill_checksum(const uint32_t *restrict v_a, uint64_t count);
