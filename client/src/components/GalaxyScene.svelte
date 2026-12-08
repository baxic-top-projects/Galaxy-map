<script>
  import { onDestroy, onMount, untrack } from 'svelte'

  let {
    galaxy,
    selectedId = null,
    stormSnapshot = null,
    onSelect = undefined,
    onHover = undefined,
    onEnterSystem = undefined,
    onLabels = undefined,
    onZoomInfo = undefined,
    onViewportTiles = undefined,
    showPoliticalMap = true,
    locale = 'ru',
    focusRequest = null,
    resetToken = 0,
    ownershipRevision = 0,
    zoomCommand = null,
  } = $props()

  let canvas = $state(null)
  let api = $state(null)
  let appliedZoomCommandSeq = $state(0)
  let appliedOwnershipRevision = $state(0)
  let appliedSystemCount = $state(untrack(() => galaxy?.systems?.length ?? -1))
  let plateHydrated = $state(
    untrack(
      () =>
        Boolean(galaxy?.meta?.systemsHydrated) ||
        Boolean(galaxy?.meta?.hasPoliticalPlate) ||
        !galaxy?.tileGrid,
    ),
  )

  onMount(() => {
    let cancelled = false
    // Capture warm-start plate prefetch before network merge replaces the prop.
    const bootGalaxy = untrack(() => galaxy)
    const bootLocale = untrack(() => locale)
    ;(async () => {
      const { createGalaxyScene } = await import('../lib/three/galaxyScene.js')
      if (cancelled || !bootGalaxy || !canvas) return
      api = await createGalaxyScene(canvas, bootGalaxy, {
        onSelect,
        onHover,
        onEnterSystem,
        onLabels,
        onZoomInfo,
        onViewportTiles,
        locale: bootLocale,
      })
      if (cancelled) {
        api?.dispose()
        api = null
        return
      }
      appliedOwnershipRevision = ownershipRevision
      appliedSystemCount = bootGalaxy.systems?.length || 0
      plateHydrated =
        Boolean(bootGalaxy?.meta?.systemsHydrated) ||
        Boolean(bootGalaxy?.meta?.hasPoliticalPlate) ||
        !bootGalaxy?.tileGrid
      if (stormSnapshot) api.setStorms(stormSnapshot)
      api.setPoliticalMap(showPoliticalMap)
    })()
    return () => {
      cancelled = true
    }
  })

  onDestroy(() => {
    api?.dispose()
    api = null
  })

  let appliedFocusKey = $state(null)
  $effect(() => {
    if (!api || !focusRequest) return
    const key = `${focusRequest.id}:${focusRequest.enterSystem ? 1 : 0}:${focusRequest.seq ?? 0}`
    if (key === appliedFocusKey) return
    appliedFocusKey = key
    const system = galaxy.byId.get(focusRequest.id)
    if (system) api.focusSystem(system, { enterSystem: !!focusRequest.enterSystem })
  })

  $effect(() => {
    const cmd = zoomCommand
    if (!api || !cmd || cmd.seq === appliedZoomCommandSeq) return
    appliedZoomCommandSeq = cmd.seq
    api.setCameraDistance?.(cmd.distance)
  })

  $effect(() => {
    if (!api) return
    void resetToken
    if (resetToken > 0) api.resetView()
  })

  $effect(() => {
    if (!api) return
    api.setSelected(selectedId)
  })

  $effect(() => {
    if (!api) return
    api.setStorms(stormSnapshot)
  })

  $effect(() => {
    if (!api) return
    api.setPoliticalMap(showPoliticalMap)
  })

  $effect(() => {
    if (!api) return
    api.setLocale(locale)
  })

  $effect(() => {
    if (!api) return
    const systems = galaxy?.systems || []
    if (systems.length === appliedSystemCount) return
    appliedSystemCount = systems.length
    api.setSystems(systems)
  })

  $effect(() => {
    if (!api) return
    api.setEdges(galaxy?.edgesDisplay || [])
  })

  $effect(() => {
    if (!api) return
    const revision = ownershipRevision
    const hydrated = Boolean(galaxy?.meta?.systemsHydrated) || !galaxy?.tileGrid
    const ownershipChanged = revision !== appliedOwnershipRevision
    if (!ownershipChanged && (plateHydrated || !hydrated)) return
    const wasHydrated = plateHydrated
    appliedOwnershipRevision = revision
    plateHydrated = hydrated
    if (!hydrated) return
    const currentGalaxy = untrack(() => galaxy)
    // Ownership edits force a fresh plate; first hydrate may use IndexedDB cache.
    api.rebuildPoliticalOwnership(currentGalaxy, {
      allowCache: !ownershipChanged || !wasHydrated,
    })
  })
</script>

<canvas bind:this={canvas} class="galaxy-canvas" aria-label="3D galaxy map"></canvas>

<style>
  .galaxy-canvas {
    display: block;
    width: 100%;
    height: 100%;
    touch-action: none;
  }
</style>
