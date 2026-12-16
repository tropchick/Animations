// Snapshot the static set *before* adding moving props and actors.
// Measure projected vertices of solid geometry; never infer 3D from colour changes.
import { V } from './stage.mjs'
import { Matrix4 } from 'three'

function witnesses(set) {
  set.updateWorldMatrix(true, true)
  const solids = []
  set.traverseVisible((mesh) => {
    if (!mesh.isMesh || mesh.isInstancedMesh || mesh.isSkinnedMesh || mesh.material.visible === false) return
    const g = mesh.geometry,
      pos = g.getAttribute('position')
    if (!pos || pos.count < 8 || g.type === 'PlaneGeometry') return
    if (!g.boundingBox) g.computeBoundingBox()
    if (Math.min(...g.boundingBox.getSize(V()).toArray()) < 0.01) return
    const points = new Map(),
      p = V()
    for (let i = 0; i < pos.count; i++) {
      p.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld)
      const key = Math.floor(p.x * 2) + ':' + Math.floor(p.y * 2) + ':' + Math.floor(p.z * 2)
      if (!points.has(key)) points.set(key, p.clone())
    }
    solids.push({ mesh, matrix: mesh.matrixWorld.clone(), points: [...points.values()] })
  })
  return solids
}

function paper(camera, actor) {
  const card = actor.card
  if (
    !card?.isMesh ||
    card.geometry.type !== 'PlaneGeometry' ||
    !card.material.map?.isCanvasTexture ||
    !card.material.depthTest ||
    !card.material.depthWrite ||
    !(card.material.alphaTest > 0)
  )
    return false
  card.updateWorldMatrix(true, false)
  const facing = V(0, 0, 1).transformDirection(card.matrixWorld).dot(camera.getWorldDirection(V()))
  return Math.abs(facing) > 0.85
}

export function spatialAudit(st, set = st.scene) {
  const fixtures = witnesses(set),
    p = V()
  return function measure(data) {
    const { camera } = st
    const a = st.audit(data)
    const matrix = new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
    const nearest = new Map(),
      cells = new Set()
    let solids = 0
    set.updateWorldMatrix(true, true)
    for (const obj of fixtures) {
      const { mesh, points } = obj
      let visible = true
      for (let node = mesh; node; node = node.parent) if (!node.visible) visible = false
      if (!visible || !mesh.matrixWorld.equals(obj.matrix) || !mesh.layers.test(camera.layers)) continue
      let present = false
      for (const point of points) {
        p.copy(point).applyMatrix4(matrix)
        if (Math.max(Math.abs(p.x), Math.abs(p.y), Math.abs(p.z)) > 1) continue
        cells.add(Math.min(3, Math.floor((1 + p.x) * 2)) + 4 * Math.min(3, Math.floor((1 + p.y) * 2)))
        const tile = Math.min(9, Math.floor((p.x + 1) * 5)) + 10 * Math.min(9, Math.floor((p.y + 1) * 5))
        const distance = -p.copy(point).applyMatrix4(camera.matrixWorldInverse).z
        nearest.set(tile, Math.min(distance, nearest.get(tile) ?? Infinity))
        present = true
      }
      if (present) solids++
    }
    const depths = [...nearest.values()].sort((a, b) => a - b)
    const actors = Object.values(data.actors ?? {})
    a.space = {
      solids,
      cells: cells.size,
      near: depths[Math.floor(depths.length * 0.08)] ?? 0,
      far: depths[Math.floor(depths.length * 0.82)] ?? 0,
      actors: actors.length,
      paper: actors.every((body) => paper(camera, body)),
      forward: camera.getWorldDirection(V()).toArray(),
      focal: camera.projectionMatrix.elements[0] / 2,
    }
    return a
  }
}
