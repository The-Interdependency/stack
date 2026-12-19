"""Ordered frame construction and exact local-ray congruence over owned UCNS.

This module does not implement a scorer or choose a function from source text.
UCNS owns every geometric type; UCHC verifies its native producer bytes.
"""
# === MODULE_BUILD ===
# id: native_execution_frames
# module_name: python_contracts.native_geometry.native_frames
# module_kind: engine
# summary: native constructor adapters and ordered local-ray congruence
# owner: Stack EDCM native source-execution research
# public_surface: NativeFrames
# internal_surface: implementation helpers
# tests: native_geometry.qualify
# rollout: explicit native-geometry selector; legacy API remains available
# rollback: select historical interpreted lane
# auth_boundary: UCNS owns geometry; UCHC verifies producer; Stack owns scoped reduction
# storage_boundary: caller-owned qualification receipt only
# network_boundary: none
# user_data_boundary: explicit source and virtual process inputs
# admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: native_execution_frames_construction
# given: ordered native participants and local rays
# then: identity, source metadata and cached summaries never decide congruence
# === END CONTRACTS ===



class NativeFrames:
    def __init__(self, ucns_source_root, producer):
        self.native = producer._native(ucns_source_root).attachment_stack
        self._tags = {}

    def text(self, value):
        """Explicit transport admission; not used to decode language state."""
        if type(value) is not str or not value:
            raise ValueError('nonempty native scalar text required')
        return self.native.stack(None, tuple(self.native.Scalar(c) for c in value))

    def seq(self, tag, children=()):
        if tag not in self._tags:
            self._tags[tag] = self.text(tag)
        return self.native.stack(None, tuple(self.native.Closed(c, 'exit-heading-v1')
                                  for c in (self._tags[tag], *tuple(children))))

    def children(self, frame, tag=None):
        if not isinstance(frame, self.native.DiskStack):
            raise TypeError('native closed frame required')
        if any(not isinstance(c, self.native.Closed) for c in frame.participants):
            raise ValueError('closed collection participants required')
        parts = tuple(c.interior for c in frame.participants)
        if tag is not None and not self.equal(parts[0], self.text(tag)):
            raise ValueError('native collection role differs')
        return parts[1:]

    def equal(self, left, right):
        pending = [(left, right)]
        while pending:
            a, b = pending.pop()
            if not isinstance(a, self.native.DiskStack) or not isinstance(b, self.native.DiskStack):
                raise TypeError('native closed frame required')
            if a.radius != b.radius or len(a.rays) != len(b.rays):
                return False
            for ar, br, ap, bp in zip(a.rays, b.rays, a.participants, b.participants):
                if ar.radius != br.radius or ar.heading != br.heading:
                    return False
                ac, bc = isinstance(ap, self.native.Closed), isinstance(bp, self.native.Closed)
                if ac != bc:
                    return False
                if ac:
                    if ap.bearing != bp.bearing:
                        return False
                    pending.append((ap.interior, bp.interior))
                elif not isinstance(ap, self.native.Scalar) or not isinstance(bp, self.native.Scalar):
                    raise ValueError('native scalar or closed participant required')
        return True

    def spell(self, frame):
        """Declared adapter/readout boundary only."""
        return ''.join(self.native.recover_scalar_rays(frame.rays))
