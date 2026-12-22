<script>
  import { onDestroy, onMount } from 'svelte'
  import GalaxyScene from './components/GalaxyScene.svelte'
  import AdminRolesPage from './components/AdminRolesPage.svelte'
  import AuthPage from './components/AuthPage.svelte'
  import MapHud from './components/MapHud.svelte'
  import ProfilePage from './components/ProfilePage.svelte'
  import RealmMapPage from './components/RealmMapPage.svelte'
  import RealmNavigation from './components/RealmNavigation.svelte'
  import SystemDetailView from './components/SystemDetailView.svelte'
  import {
    loadGalaxy,
    loadGalaxyEdges,
    loadGalaxyFromCache,
    loadGalaxyMap,
    loadGalaxySearch,
    loadGalaxySystemsTile,
    loadSystemDetail,
    mapPool,
    persistGalaxyEdges,
    persistGalaxySearch,
    persistGalaxySystemsSnapshot,
    persistGalaxyTilesFromSystems,
    systemLabel,
  } from './lib/galaxy/loadGalaxy.js'
  import { allTiles, allTilesCenterOut, expandTiles, tileKey } from './lib/galaxy/mapTiles.js'
  import { updateSystemOwner } from './lib/galaxy/ownershipApi.js'
  import { estimateZoom } from './lib/galaxy/labelLod.js'
  import { connectStormSocket, stormForSystem } from './lib/galaxy/stormsApi.js'
  import { fetchAssetManifest } from './lib/galaxy/assetsApi.js'
  import { applyAssetManifest, mapTexturePath } from './lib/galaxy/modelCatalog.js'
  import { fetchFlagManifest } from './lib/galaxy/flagsApi.js'
  import { applyFlagManifest } from './lib/galaxy/flagCatalog.js'
  import { annotateDestroyedWorlds } from './lib/galaxy/destroyedWorlds.js'
  import { fetchHymnManifest } from './lib/galaxy/hymnsApi.js'
  import { applyHymnManifest } from './lib/galaxy/hymnCatalog.js'
  import {
    isHymnMuted,
    playHymnForStem,
    setHymnMuted,
    stopHymn,
    subscribeHymnPlayer,
  } from './lib/galaxy/hymnPlayer.js'
  import { pageFromPath } from './lib/realms/realmCatalog.js'
  import {
    localeFromPath,
    localizedPath,
    stripLocalePrefix,
  } from './lib/i18n/localePath.js'
  import {
    bootstrapSession,
    exchangeGoogleCode,
    logout as logoutAccount,
  } from './lib/auth/authApi.js'

  function authPageFromPath(pathname) {
    const path = stripLocalePrefix(pathname)
    return {
      '/login': 'login',
      '/register': 'register',
      '/forgot-password': 'forgot',
      '/reset-password': 'reset',
      '/verify-email': 'verify',
      '/auth/callback': 'callback',
      '/profile': 'profile',
      '/admin/roles': 'admin',
    }[path] || null
  }

  let galaxy = $state(null)
  let error = $state('')
  let loading = $state(true)
  function initialLocale() {
    const pathLocale = localeFromPath(window.location.pathname)
    if (stripLocalePrefix(window.location.pathname) !== '/auth/callback') return pathLocale
    try {
      return sessionStorage.getItem('galaxy-locale') === 'en' ? 'en' : pathLocale
    } catch {
      return pathLocale
    }
  }

  let locale = $state(initialLocale())
  let page = $state(pageFromPath(window.location.pathname))
  let authPage = $state(authPageFromPath(window.location.pathname))
  let user = $state(null)
  let authLoading = $state(true)
  let selected = $state(null)
  let selectedPlanet = $state(null)
  let detail = $state(null)
  let polityFilter = $state('')
  let mode = $state('galaxy')

  $effect(() => {
    const english = locale === 'en'
    const title = english
      ? 'Galaxy Map TheUniverseOfStories'
      : 'Карта галактики TheUniverseOfStories'
    const description = english
      ? 'Interactive galaxy map of TheUniverseOfStories: star systems, worlds, polities and hypercorridors.'
      : 'Интерактивная карта галактики TheUniverseOfStories: звёздные системы, миры, государства и гиперкоридоры.'
    document.documentElement.lang = locale
    document.title = title
    document.querySelector('meta[name="description"]')?.setAttribute('content', description)
    document.querySelector('meta[property="og:title"]')?.setAttribute('content', title)
    document.querySelector('meta[property="og:description"]')?.setAttribute('content', description)
    document.querySelector('meta[name="twitter:title"]')?.setAttribute('content', title)
    document.querySelector('meta[name="twitter:description"]')?.setAttribute('content', description)
    try {
      sessionStorage.setItem('galaxy-locale', locale)
    } catch {
      // Ignore private-mode storage failures.
    }
  })
  let bodiesPaused = $state(false)
  let labels = $state([])
  let showPoliticalMap = $state(true)
  let focusRequest = $state(null)
  let resetToken = $state(0)
  let zoom = $state(1)
  let zoomInfo = $state({ distance: 66, minDistance: 4, maxDistance: 110, zoom: 1 })
  let zoomCommand = $state(null)
  let zoomCommandSeq = 0
  let soundMuted = $state(isHymnMuted())
  let hymnMuteUnsub = null
  let stormSnapshot = $state(null)
  let stormStatus = $state('closed')
  let stormSocket = null
  let ownerSaving = $state(false)
  let ownerError = $state('')
  let ownershipRevision = $state(0)
  const starfieldUrl = $derived(mapTexturePath('system_starfield.png', 'v=2'))

  const selectedStorm = $derived(stormForSystem(stormSnapshot, selected?.id))

  function handleRouteChange() {
    const pathLocale = localeFromPath(window.location.pathname)
    const callbackPath = stripLocalePrefix(window.location.pathname) === '/auth/callback'
    if (!callbackPath) locale = pathLocale
    else {
      try {
        locale = sessionStorage.getItem('galaxy-locale') === 'en' ? 'en' : pathLocale
      } catch {
        locale = pathLocale
      }
    }
    page = pageFromPath(window.location.pathname)
    authPage = authPageFromPath(window.location.pathname)
  }

  function navigatePath(path) {
    const localized = localizedPath(locale, path)
    const current = `${window.location.pathname}${window.location.search}`
    if (current !== localized) window.history.pushState({}, '', localized)
    handleRouteChange()
  }

  function navigate(nextPage, path) {
    const localized = localizedPath(locale, path)
    if (window.location.pathname !== localized) window.history.pushState({}, '', localized)
    page = nextPage
    authPage = null
    if (nextPage === 'universe') mode = 'galaxy'
  }

  function setLocale(nextLocale) {
    locale = nextLocale === 'en' ? 'en' : 'ru'
    const nextPath = `${localizedPath(locale, stripLocalePrefix(window.location.pathname))}${window.location.search}`
    const current = `${window.location.pathname}${window.location.search}`
    if (current !== nextPath) window.history.pushState({}, '', nextPath)
    handleRouteChange()
  }

  async function loadWithRetry(loader, attempts = 3) {
    let lastError
    for (let attempt = 0; attempt < attempts; attempt += 1) {
      try {
        return await loader()
      } catch (err) {
        lastError = err
        if (attempt + 1 < attempts) {
          await new Promise((resolve) => setTimeout(resolve, 750 * 2 ** attempt))
        }
      }
    }
    throw lastError
  }

  const loadedTiles = new Set()
  const inFlightTiles = new Set()
  let cacheRevision = $state(null)
  /** Accumulates tile systems without per-tile reactive scene rebuilds. */
  let pendingById = null
  let systemsDirty = false

  function resetPendingSystems(fromGalaxy = galaxy) {
    pendingById = new Map(fromGalaxy?.byId || [])
    systemsDirty = false
  }

  function absorbSystems(chunkSystems) {
    if (!galaxy || !chunkSystems?.length) return
    if (!pendingById) pendingById = new Map(galaxy.byId)
    for (const system of chunkSystems) pendingById.set(system.id, system)
    systemsDirty = true
  }

  function flushSystems() {
    if (!galaxy || !pendingById || !systemsDirty) return
    systemsDirty = false
    const systems = Array.from(pendingById.values())
    const byId = new Map(pendingById)
    galaxy = {
      ...galaxy,
      systems,
      byId,
    }
    pendingById = new Map(byId)
  }

  /**
   * @param {Array<{tx:number,ty:number}>} tiles
   * @param {{ mode?: 'viewport' | 'silent' }} [options]
   * - viewport: one scene update when this batch finishes (pan/zoom)
   * - silent: absorb only; caller flushes (cold hydrate / warm revalidate)
   */
  async function ensureTiles(tiles, { mode = 'viewport' } = {}) {
    const revision = cacheRevision || galaxy?.cacheRevision || null
    const missing = []
    for (const tile of tiles || []) {
      const key = tileKey(tile.tx, tile.ty)
      if (loadedTiles.has(key) || inFlightTiles.has(key)) continue
      inFlightTiles.add(key)
      missing.push(tile)
    }
    if (!missing.length) return
    await mapPool(missing, 16, async (tile) => {
      const key = tileKey(tile.tx, tile.ty)
      try {
        const data = await loadWithRetry(() =>
          loadGalaxySystemsTile(tile.tx, tile.ty, undefined, { revision }),
        )
        loadedTiles.add(key)
        absorbSystems(data.systems)
      } finally {
        inFlightTiles.delete(key)
      }
    })
    if (mode !== 'silent') flushSystems()
  }

  function handleViewportTiles(tiles) {
    const grid = galaxy?.tileGrid
    if (!grid) return
    // Until the full catalog is ready, ignore viewport dribbles — cold start
    // paints all stars once when hydrate finishes (no portion flicker).
    if (!galaxy?.meta?.systemsHydrated) return
    void ensureTiles(expandTiles(tiles, 1, grid.size), { mode: 'silent' })
  }

  function startPoliticalPlatePrefetch(target, loc = locale) {
    if (!target?.systems?.length) return
    void import('./lib/three/galaxyScene.js')
      .then((mod) => {
        mod.prefetchPoliticalPlate(target, loc)
      })
      .catch(() => {
        // Scene module may still be loading; createGalaxyScene will build the plate.
      })
  }

  function applyFullCatalog(full) {
    if (!galaxy || !full) return
    const grid = galaxy.tileGrid || full.tileGrid
    const revision = cacheRevision || galaxy.cacheRevision || null
    galaxy = {
      ...galaxy,
      systems: full.systems,
      byId: full.byId,
      edgesCanon: full.edgesCanon,
      edgesDisplay: full.edgesDisplay,
      search: full.search,
      meta: {
        ...galaxy.meta,
        ...(full.meta || {}),
        systemsHydrated: true,
        hasPoliticalPlate: galaxy.meta?.hasPoliticalPlate,
        edgeCountDisplay: full.edgesDisplay?.length || 0,
        edgeCountCanon: full.edgesCanon?.length || 0,
      },
      _cachedPoliticalPlate: galaxy._cachedPoliticalPlate,
      _plateBitmapPromise: galaxy._plateBitmapPromise,
    }
    resetPendingSystems(galaxy)
    if (grid) {
      for (const tile of allTiles(grid.size)) {
        loadedTiles.add(tileKey(tile.tx, tile.ty))
      }
    }
    if (revision) {
      void persistGalaxySystemsSnapshot(revision, full.systems)
      void persistGalaxyEdges(revision, {
        edgesCanon: full.edgesCanon,
        edgesDisplay: full.edgesDisplay,
      })
      void persistGalaxySearch(revision, full.search)
      void persistGalaxyTilesFromSystems(revision, full.systems, grid)
    }
    // Bake the political fill during the boot screen / before stars mount.
    startPoliticalPlatePrefetch(galaxy)
  }

  async function hydrateGalaxySlices() {
    const grid = galaxy?.tileGrid
    const revision = cacheRevision || galaxy?.cacheRevision || null

    // Warm start already has the full catalog — only refill missing slices.
    if (galaxy?.meta?.systemsHydrated) {
      const tasks = []
      if (!galaxy.edgesDisplay?.length) {
        tasks.push(
          loadWithRetry(() => loadGalaxyEdges()).then((edges) => {
            galaxy = {
              ...galaxy,
              edgesCanon: edges.edgesCanon,
              edgesDisplay: edges.edgesDisplay,
              meta: {
                ...galaxy.meta,
                edgeCountDisplay: edges.edgesDisplay.length,
                edgeCountCanon: edges.edgesCanon.length,
              },
            }
            if (revision) void persistGalaxyEdges(revision, edges)
          }),
        )
      }
      // Always revalidate search: its contents can change while the catalog
      // revision stays stable (for example when nested bodies become indexed).
      tasks.push(
        loadWithRetry(() => loadGalaxySearch()).then((search) => {
          galaxy = { ...galaxy, search }
          if (revision) void persistGalaxySearch(revision, search)
        }),
      )
      if (tasks.length) await Promise.allSettled(tasks)
      return
    }

    // Cold start: one full catalog request instead of 256 tile round-trips.
    try {
      const full = await loadWithRetry(() => loadGalaxy())
      applyFullCatalog(full)
      return
    } catch {
      // Fall back to spatial tiles if the bulk index is unavailable.
    }

    const edgesPromise = loadWithRetry(() => loadGalaxyEdges())
    const searchPromise = loadWithRetry(() => loadGalaxySearch())
    const systemsPromise = grid
      ? ensureTiles(allTilesCenterOut(grid.size), { mode: 'silent' }).then(() => {
          flushSystems()
        })
      : Promise.resolve()

    const [edgesResult, searchResult, systemsResult] = await Promise.allSettled([
      edgesPromise,
      searchPromise,
      systemsPromise,
    ])
    if (!galaxy) return
    let next = galaxy
    if (edgesResult.status === 'fulfilled') {
      next = {
        ...next,
        edgesCanon: edgesResult.value.edgesCanon,
        edgesDisplay: edgesResult.value.edgesDisplay,
        meta: {
          ...next.meta,
          edgeCountDisplay: edgesResult.value.edgesDisplay.length,
          edgeCountCanon: edgesResult.value.edgesCanon.length,
        },
      }
      if (revision) void persistGalaxyEdges(revision, edgesResult.value)
    }
    if (searchResult.status === 'fulfilled') {
      next = {
        ...next,
        search: searchResult.value,
      }
      if (revision) void persistGalaxySearch(revision, searchResult.value)
    }
    next = {
      ...next,
      meta: {
        ...next.meta,
        systemsHydrated: systemsResult.status === 'fulfilled',
      },
    }
    galaxy = next
    if (systemsResult.status === 'fulfilled' && revision) {
      void persistGalaxySystemsSnapshot(revision, next.systems)
    }
  }

  onMount(async () => {
    window.addEventListener('popstate', handleRouteChange)
    // Warm cache + scene module decode in parallel with auth — don't block
    // the political plate behind session bootstrap.
    void import('./lib/three/galaxyScene.js')
    fetchAssetManifest()
      .then((manifest) => applyAssetManifest(manifest))
      .catch(() => {
        // Keep local /models fallbacks when asset-service is unavailable.
      })
    fetchFlagManifest()
      .then((manifest) => applyFlagManifest(manifest))
      .catch(() => {
        // Territory flags stay hidden when flag-service is unavailable.
      })
    fetchHymnManifest()
      .then((manifest) => applyHymnManifest(manifest))
      .catch(() => {
        // Public S3 fallback still plays hymns when hymn-service is down.
      })
    hymnMuteUnsub = subscribeHymnPlayer(() => {
      soundMuted = isHymnMuted()
    })
    const authPromise = (async () => {
      try {
        if (authPage === 'callback') {
          const code = new URLSearchParams(window.location.search).get('code')
          if (code) user = await exchangeGoogleCode(code)
          navigatePath('/')
        } else {
          user = await bootstrapSession()
        }
      } catch {
        user = null
      } finally {
        authLoading = false
      }
    })()
    const warmPromise = loadGalaxyFromCache()

    try {
      const warm = await warmPromise
      let warmHydrated = false
      if (warm?.galaxy) {
        cacheRevision = warm.revision
        for (const key of warm.tileKeys || []) loadedTiles.add(key)
        galaxy = warm.galaxy
        resetPendingSystems(warm.galaxy)
        warmHydrated = Boolean(
          warm.systemsHydrated || warm.galaxy.meta?.systemsHydrated,
        )
        // Only leave the boot screen when the local catalog is already complete.
        if (warmHydrated) {
          startPoliticalPlatePrefetch(warm.galaxy)
          loading = false
        }
      }

      const previousRevision = cacheRevision
      // Race the full index with map bootstrap so cold start is not map→wait→galaxy.
      const fullPromise = warmHydrated
        ? null
        : loadWithRetry(() => loadGalaxy())
      const nextMap = await loadWithRetry(() =>
        loadGalaxyMap(undefined, { previousRevision }),
      )
      if (previousRevision && nextMap.cacheRevision !== previousRevision) {
        loadedTiles.clear()
      }
      cacheRevision = nextMap.cacheRevision
      // Keep already-cached systems when revision matches; only replace seed/meta.
      if (galaxy && previousRevision && previousRevision === nextMap.cacheRevision) {
        const byId = new Map(galaxy.byId)
        for (const system of nextMap.systems || []) byId.set(system.id, system)
        galaxy = {
          ...nextMap,
          systems: Array.from(byId.values()),
          byId,
          edgesCanon: galaxy.edgesCanon,
          edgesDisplay: galaxy.edgesDisplay,
          search: galaxy.search,
          _cachedPoliticalPlate: galaxy._cachedPoliticalPlate,
          _plateBitmapPromise: galaxy._plateBitmapPromise,
          _politicalPlatePromise: galaxy._politicalPlatePromise,
          meta: {
            ...nextMap.meta,
            systemsHydrated: galaxy.meta?.systemsHydrated,
            hasPoliticalPlate: galaxy.meta?.hasPoliticalPlate,
          },
        }
        if (warmHydrated) startPoliticalPlatePrefetch(galaxy)
      } else {
        galaxy = nextMap
      }
      resetPendingSystems(galaxy)

      if (warmHydrated) {
        loading = false
        void hydrateGalaxySlices()
      } else {
        // Stay on "Загрузка галактики…" until the full catalog is applied —
        // never flash the ~seed-sized map (e.g. 567 systems) in the HUD.
        try {
          const full = fullPromise
            ? await fullPromise
            : await loadWithRetry(() => loadGalaxy())
          applyFullCatalog(full)
        } catch {
          await hydrateGalaxySlices()
          if (galaxy?.meta?.systemsHydrated) startPoliticalPlatePrefetch(galaxy)
        }
        loading = false
      }
    } catch (err) {
      if (!galaxy) error = err instanceof Error ? err.message : String(err)
      loading = false
    }

    await authPromise

    stormSocket = connectStormSocket({
      onSnapshot(snapshot) {
        stormSnapshot = snapshot
      },
      onStatus(status) {
        stormStatus = status
      },
    })
  })

  onDestroy(() => {
    window.removeEventListener('popstate', handleRouteChange)
    hymnMuteUnsub?.()
    hymnMuteUnsub = null
    stopHymn()
    stormSocket?.close()
    stormSocket = null
  })

  $effect(() => {
    const current = selected
    if (!current) {
      detail = null
      selectedPlanet = null
      return
    }
    selectedPlanet = null
    let cancelled = false
    loadSystemDetail(current)
      .then((data) => {
        if (!cancelled) {
          detail = annotateDestroyedWorlds(
            {
              ...data,
              token: data.token || current.token,
              canonicalStem: data.stem,
              stem: current.stem,
            },
            current.stem,
          )
        }
      })
      .catch(() => {
        if (!cancelled) detail = null
      })
    return () => {
      cancelled = true
    }
  })

  const visibleSystems = $derived.by(() => {
    if (!galaxy) return []
    if (!polityFilter) return galaxy.systems
    return galaxy.systems.filter((system) => system.stem === polityFilter)
  })

  const filteredGalaxy = $derived.by(() => {
    if (!galaxy) return null
    if (!polityFilter) return galaxy
    const systems = visibleSystems
    const ids = new Set(systems.map((system) => system.id))
    const edgesDisplay = (galaxy.edgesDisplay ?? []).filter(
      (edge) => ids.has(edge.a) && ids.has(edge.b),
    )
    const edgesCanon = (galaxy.edgesCanon ?? []).filter(
      (edge) => ids.has(edge.a) && ids.has(edge.b),
    )
    return {
      ...galaxy,
      systems,
      byId: new Map(systems.map((system) => [system.id, system])),
      edgesDisplay,
      edgesCanon,
      // Keep meta.systemCount / polities as the full catalog so the HUD filter
      // list and subset detection stay intact. Scene labels use present stems.
      meta: {
        ...galaxy.meta,
        edgeCountDisplay: edgesDisplay.length,
        edgeCountCanon: edgesCanon.length,
        polityFiltered: true,
      },
    }
  })

  function playPolityHymn(system) {
    const stem = system?.stem || null
    if (stem) playHymnForStem(stem)
    else stopHymn()
  }

  function handleSelect(system) {
    selected = system
    ownerError = ''
    playPolityHymn(system)
  }

  function handleEnterSystem(system) {
    selected = system
    selectedPlanet = null
    ownerError = ''
    bodiesPaused = false
    mode = 'system'
    playPolityHymn(system)
  }

  function handleSelectPlanet(planet) {
    if (!planet) {
      selectedPlanet = null
      return
    }
    const annotated = annotateDestroyedWorlds(
      {
        stem: selected?.stem || detail?.stem,
        token: selected?.token || detail?.token,
        worlds: [planet],
      },
      selected?.stem || detail?.stem,
    ).worlds?.[0]
    selectedPlanet = annotated || planet
  }

  async function handleSearchSelect(entry) {
    const system = galaxy?.byId.get(entry.id)
    if (!system) return
    selected = system
    selectedPlanet = null
    ownerError = ''
    // Enter system mode directly. Do not leave focusRequest.enterSystem=true —
    // GalaxyScene unmounts while mode==='system', and remounting on "back to
    // galaxy" would re-fire enterSystem and bounce the user back into the system.
    focusRequest = null
    mode = 'system'
    playPolityHymn(system)
  }

  function applyOwnerLocally(systemId, stem, patch = {}) {
    if (!galaxy) return null
    const current = galaxy.byId.get(systemId)
    if (!current) return null
    const nextSystem = {
      ...current,
      ...patch,
      canonicalStem: current.canonicalStem || current.stem,
      stem,
    }
    const systems = galaxy.systems.map((system) =>
      system.id === systemId ? nextSystem : system,
    )
    const search = galaxy.search.map((entry) =>
      entry.id === systemId ? { ...entry, stem } : entry,
    )
    galaxy = {
      ...galaxy,
      systems,
      search,
      byId: new Map(systems.map((system) => [system.id, system])),
    }
    return nextSystem
  }

  async function handleOwnerChange(system, stem) {
    if (!system || !stem || system.stem === stem || ownerSaving) return
    ownerSaving = true
    ownerError = ''
    const previousStem = system.stem
    const optimistic = applyOwnerLocally(system.id, stem)
    if (optimistic) selected = optimistic
    if (detail?.id === system.id) {
      detail = {
        ...detail,
        canonicalStem: detail.canonicalStem || detail.stem,
        stem,
      }
    }
    ownershipRevision += 1
    try {
      const persisted = await updateSystemOwner(system.id, stem)
      const synced = applyOwnerLocally(system.id, stem, {
        token: persisted.token,
        nameEn: persisted.nameEn,
        nameRu: persisted.nameRu,
        worldCount: persisted.worldCount,
      })
      if (synced) selected = synced
      if (detail?.id === system.id) {
        detail = { ...detail, ...persisted }
      }
    } catch (err) {
      applyOwnerLocally(system.id, previousStem)
      if (selected?.id === system.id) {
        selected = galaxy?.byId.get(system.id) || selected
      }
      if (detail?.id === system.id) {
        detail = { ...detail, stem: previousStem }
      }
      ownershipRevision += 1
      ownerError = err instanceof Error ? err.message : String(err)
    } finally {
      ownerSaving = false
    }
  }

  function handleLabels(nextLabels, nextZoom) {
    labels = nextLabels
    zoom = nextZoom ?? estimateZoom(8)
  }

  function handleZoomInfo(info) {
    if (!info) return
    zoomInfo = {
      distance: Number(info.distance) || zoomInfo.distance,
      minDistance: Number(info.minDistance) || zoomInfo.minDistance,
      maxDistance: Number(info.maxDistance) || zoomInfo.maxDistance,
      zoom: Number(info.zoom) || zoomInfo.zoom,
    }
    if (Number.isFinite(info.zoom)) zoom = info.zoom
  }

  function requestZoomDistance(distance) {
    zoomCommandSeq += 1
    zoomCommand = { seq: zoomCommandSeq, distance }
  }

  function handleZoomNorm(norm) {
    const min = zoomInfo.minDistance
    const max = zoomInfo.maxDistance
    if (!(max > min)) return
    const t = Math.min(1, Math.max(0, Number(norm) || 0))
    // Slider top / high value = zoom in (closer camera).
    requestZoomDistance(max - t * (max - min))
  }

  function handleZoomStep(direction) {
    const min = zoomInfo.minDistance
    const max = zoomInfo.maxDistance
    if (!(max > min)) return
    const span = max - min
    const step = span * 0.08 * (direction < 0 ? 1 : -1)
    requestZoomDistance(Math.min(max, Math.max(min, zoomInfo.distance + step)))
  }

  async function handleLogout() {
    try {
      await logoutAccount()
    } finally {
      user = null
      navigatePath('/')
    }
  }

</script>

{#if authLoading && authPage}
  <main class="boot">Загрузка профиля…</main>
{:else if authPage === 'profile' && user}
  <ProfilePage
    {user}
    {locale}
    onUpdated={(value) => (user = value)}
    onBack={() => navigatePath('/')}
  />
{:else if authPage === 'admin' && user?.role === 'ADMIN'}
  <AdminRolesPage {locale} onBack={() => navigatePath('/')} />
{:else if authPage && authPage !== 'callback'}
  <AuthPage
    mode={(authPage === 'profile' || authPage === 'admin') ? 'login' : authPage}
    {locale}
    onAuthenticated={(value) => {
      user = value
      navigatePath('/')
    }}
    onNavigate={navigatePath}
  />
{:else if page !== 'universe'}
  <RealmMapPage realmId={page} {locale} />
{:else if loading}
  <main class="boot">Загрузка галактики…</main>
{:else if error}
  <main class="boot error">{error}</main>
{:else if filteredGalaxy}
  <main class="app-shell">
    {#if mode === 'galaxy'}
      {#key polityFilter}
        <GalaxyScene
          galaxy={filteredGalaxy}
          selectedId={selected?.id || null}
          {focusRequest}
          {resetToken}
          {stormSnapshot}
          {showPoliticalMap}
          {locale}
          ownershipRevision={ownershipRevision}
          {zoomCommand}
          onSelect={handleSelect}
          onEnterSystem={handleEnterSystem}
          onLabels={handleLabels}
          onZoomInfo={handleZoomInfo}
          onViewportTiles={handleViewportTiles}
        />
      {/key}

      <div class="labels" aria-hidden="true">
        {#each labels as label}
          {#if label.visible}
            <div
              class="label"
              class:capital={label.system.capital}
              class:selected={label.id === selected?.id}
              style={`left:${label.x}px;top:${label.y}px`}
            >
              {systemLabel(label.system, locale)}
            </div>
          {/if}
        {/each}
      </div>
    {:else}
      <section class="system-mode" style={`--starfield:url('${starfieldUrl}')`}>
        <SystemDetailView
          {detail}
          {galaxy}
          {locale}
          storm={selectedStorm}
          {bodiesPaused}
          {zoomCommand}
          onZoomInfo={handleZoomInfo}
          onZoomOut={() => {
            mode = 'galaxy'
            selectedPlanet = null
            bodiesPaused = false
            focusRequest = null
            resetToken += 1
          }}
          onTravelTo={handleEnterSystem}
          onSelectPlanet={handleSelectPlanet}
        />
      </section>
    {/if}

    <MapHud
      galaxy={filteredGalaxy}
      {locale}
      {selected}
      {selectedPlanet}
      {detail}
      {polityFilter}
      {mode}
      {showPoliticalMap}
      {ownerSaving}
      {ownerError}
      {user}
      {zoomInfo}
      {soundMuted}
      storm={selectedStorm}
      stormCount={stormSnapshot?.storms?.length || 0}
      {stormStatus}
      onLocale={setLocale}
      onPoliticalMap={(value) => (showPoliticalMap = value)}
      onPolityFilter={(value) => {
        polityFilter = value
        selected = null
        selectedPlanet = null
        mode = 'galaxy'
        stopHymn()
      }}
      onOwnerChange={handleOwnerChange}
      onLogin={() => navigatePath('/login')}
      onProfile={() => navigatePath('/profile')}
      onAdmin={() => navigatePath('/admin/roles')}
      onLogout={handleLogout}
      onSearchSelect={handleSearchSelect}
      onZoomNorm={handleZoomNorm}
      onZoomStep={handleZoomStep}
      onSoundMuted={(value) => setHymnMuted(value)}
      onReset={() => {
        mode = 'galaxy'
        selected = null
        selectedPlanet = null
        resetToken += 1
        stopHymn()
      }}
      onCloseSelected={() => {
        selected = null
        selectedPlanet = null
        stopHymn()
      }}
      onSelectPlanet={handleSelectPlanet}
      onEnterSystem={handleEnterSystem}
      {bodiesPaused}
      onBodiesPaused={(value) => {
        bodiesPaused = value
      }}
      onBackToGalaxy={() => {
        mode = 'galaxy'
        selectedPlanet = null
        bodiesPaused = false
        focusRequest = null
        resetToken += 1
      }}
    />
  </main>
{/if}

{#if !authPage}
  <RealmNavigation
    current={page}
    {locale}
    onNavigate={navigate}
  />
{/if}

<style>
  :global(:root) {
    color-scheme: dark;
    font-family: 'Segoe UI', 'Trebuchet MS', sans-serif;
    background: #05070f;
    color: #e8eef8;
  }

  :global(html),
  :global(body),
  :global(#app) {
    margin: 0;
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: #05070f;
  }

  .boot {
    min-height: 100vh;
    display: grid;
    place-items: center;
    letter-spacing: 0.04em;
  }

  .boot.error {
    color: #ff8f8f;
    padding: 2rem;
    text-align: center;
  }

  .app-shell,
  .system-mode {
    position: relative;
    width: 100vw;
    height: 100vh;
    overflow: hidden;
  }

  .app-shell {
    background:
      radial-gradient(circle at 50% 45%, rgba(40, 70, 140, 0.28), transparent 42%),
      #05070f;
  }

  .system-mode {
    padding: 0;
    box-sizing: border-box;
    background:
      linear-gradient(rgba(0, 0, 0, 0.68), rgba(0, 0, 0, 0.68)),
      #000 var(--starfield) center / cover no-repeat;
  }

  .labels {
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 3;
  }

  .label {
    position: absolute;
    transform: translate(-50%, -140%);
    padding: 0.15rem 0.4rem;
    border-radius: 999px;
    background: rgba(5, 10, 20, 0.55);
    border: 1px solid rgba(180, 210, 255, 0.18);
    font-size: 0.72rem;
    white-space: nowrap;
    color: #d5e4ff;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.8);
  }

  .label.capital {
    color: #ffe29a;
    border-color: rgba(255, 210, 120, 0.45);
  }

  .label.selected {
    color: #ffffff;
    border-color: rgba(120, 180, 255, 0.8);
    background: rgba(30, 70, 140, 0.55);
  }
</style>
