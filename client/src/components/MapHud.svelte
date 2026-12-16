<script>
  import { filterSearch, searchResultLabel } from '../lib/galaxy/search.js'
  import {
    flagUrlForStem,
    getFlagCatalogRevision,
    subscribeFlagCatalog,
  } from '../lib/galaxy/flagCatalog.js'
  import { isDestroyedWorld } from '../lib/galaxy/destroyedWorlds.js'
  import { polityLabel, systemLabel, systemSignature } from '../lib/galaxy/loadGalaxy.js'
  import { createPanelDrag, loadPanelPos } from '../lib/ui/panelDrag.js'
  import UserMenu from './UserMenu.svelte'

  const PANEL_POS_KEY = 'map-hud-panel'

  let {
    galaxy,
    locale = 'ru',
    selected = null,
    selectedPlanet = null,
    detail = null,
    polityFilter = '',
    onLocale = undefined,
    onSearchSelect = undefined,
    onPolityFilter = undefined,
    onOwnerChange = undefined,
    ownerSaving = false,
    ownerError = '',
    onReset = undefined,
    onBackToGalaxy = undefined,
    onCloseSelected = undefined,
    onEnterSystem = undefined,
    onSelectPlanet = undefined,
    onBodiesPaused = undefined,
    bodiesPaused = false,
    onPoliticalMap = undefined,
    showPoliticalMap = true,
    user = null,
    onLogin = undefined,
    onProfile = undefined,
    onAdmin = undefined,
    onLogout = undefined,
    mode = 'galaxy',
    zoomInfo = null,
    onZoomNorm = undefined,
    onZoomStep = undefined,
    soundMuted = false,
    onSoundMuted = undefined,
  } = $props()

  const zoomNorm = $derived.by(() => {
    const min = Number(zoomInfo?.minDistance)
    const max = Number(zoomInfo?.maxDistance)
    const distance = Number(zoomInfo?.distance)
    if (!(max > min) || !Number.isFinite(distance)) return 0.35
    return Math.min(1, Math.max(0, (max - distance) / (max - min)))
  })
  const zoomSliderValue = $derived(Math.round(zoomNorm * 1000))

  let query = $state('')
  let overviewDismissed = $state(false)
  let detailDismissed = $state(false)
  let panelPos = $state(loadPanelPos(PANEL_POS_KEY))
  let panelDragging = $state(false)
  let panelPassThrough = $state(false)
  let narrowViewport = $state(false)
  let results = $derived(
    filterSearch(galaxy?.search || [], query, {
      locale,
      // Soft cap for fuzzy hits; every exact same-name world is kept.
      limit: 40,
      stem: polityFilter || null,
    }),
  )

  function searchEntryMeta(entry) {
    const kindLabel =
      entry.kind === 'world'
        ? locale === 'en'
          ? 'world'
          : 'мир'
        : entry.kind === 'satellite'
          ? locale === 'en'
            ? 'satellite'
            : 'спутник'
          : entry.kind === 'uninhabited'
            ? locale === 'en'
              ? 'uninhabited planet'
              : 'необитаемая планета'
            : locale === 'en'
              ? 'system'
              : 'система'
    const polity = entry.stem ? galaxy?.polityByStem?.get(entry.stem) : null
    const polityName = polity
      ? polityLabel(polity, locale)
      : entry.stem || ''
    const isBody =
      entry.kind === 'world' ||
      entry.kind === 'satellite' ||
      entry.kind === 'uninhabited'
    const hostToken =
      isBody && String(entry.id || '').includes(':')
        ? String(entry.id).split(':').slice(1).join(':')
        : ''
    const hostSystem = isBody
      ? galaxy?.byId?.get(entry.id)
      : null
    const host = hostSystem
      ? systemLabel(hostSystem, locale)
      : hostToken
    const destroyed =
      entry.kind === 'world' &&
      isDestroyedWorld(entry, entry.stem || null, hostToken || null)
    return { kindLabel, polityName, host, destroyed }
  }

  let flagRevision = $state(getFlagCatalogRevision())
  let flagBroken = $state(false)

  $effect(() => subscribeFlagCatalog(() => {
    flagRevision = getFlagCatalogRevision()
  }))

  $effect(() => {
    void selected?.stem
    flagBroken = false
  })

  const selectedPolity = $derived(
    selected?.stem ? galaxy.polityByStem.get(selected.stem) : null,
  )
  const selectedFlagUrl = $derived.by(() => {
    void flagRevision
    return flagUrlForStem(selected?.stem)
  })
  const selectedPlanetDestroyed = $derived(
    Boolean(
      selectedPlanet?.destroyed ||
        isDestroyedWorld(
          selectedPlanet,
          selected?.stem || detail?.stem,
          selected?.token || detail?.token || null,
        ),
    ),
  )
  const canEditOwner = $derived(
    user?.role === 'ADMIN' && !!selected && selected.kind !== 'well',
  )

  function worldDestroyed(world) {
    return Boolean(
      world?.destroyed ||
        isDestroyedWorld(
          world,
          selected?.stem || detail?.stem,
          selected?.token || detail?.token || null,
        ),
    )
  }
  const panelVisible = $derived(selected ? !detailDismissed : !overviewDismissed)
  const panelTransform = $derived(
    narrowViewport && !selected
      ? `translate3d(${panelPos.x}px, calc(-50% + ${panelPos.y}px), 0)`
      : `translate3d(${panelPos.x}px, ${panelPos.y}px, 0)`,
  )

  const panelDrag = createPanelDrag(
    () => panelPos,
    (pos) => {
      panelPos = pos
    },
    PANEL_POS_KEY,
    {
      onActive(active) {
        panelDragging = active
      },
    },
  )

  $effect(() => {
    if (selected) {
      overviewDismissed = false
      detailDismissed = false
    }
  })

  $effect(() => {
    if (selectedPlanet) detailDismissed = false
  })

  // After a fresh selection the centered mobile panel sits over the star and
  // steals the second tap of a double-tap. Let taps pass through briefly.
  $effect(() => {
    const id = selected?.id || null
    if (!id || mode !== 'galaxy') {
      panelPassThrough = false
      return
    }
    panelPassThrough = true
    const timer = setTimeout(() => {
      panelPassThrough = false
    }, 500)
    return () => clearTimeout(timer)
  })

  $effect(() => {
    const mq = window.matchMedia('(max-width: 820px)')
    const sync = () => {
      narrowViewport = mq.matches
    }
    sync()
    mq.addEventListener('change', sync)
    return () => mq.removeEventListener('change', sync)
  })

  let hudInset = $state(0)
  $effect(() => {
    // Keep the system dossier below the top HUD so the title stays tappable.
    if (!narrowViewport || !selected) {
      hudInset = 0
      return
    }
    const hud = document.querySelector('.hud-top')
    if (!hud) return
    const sync = () => {
      const rect = hud.getBoundingClientRect()
      hudInset = Math.ceil(rect.bottom + 10)
    }
    sync()
    const ro = new ResizeObserver(sync)
    ro.observe(hud)
    window.addEventListener('resize', sync)
    return () => {
      ro.disconnect()
      window.removeEventListener('resize', sync)
    }
  })

  function handleClosePanel() {
    if (selectedPlanet) {
      onSelectPlanet?.(null)
      return
    }
    if (selected) {
      // Hide the dossier only. Leaving the system is a separate action.
      detailDismissed = true
      if (mode === 'galaxy') {
        overviewDismissed = true
        onCloseSelected?.()
      }
      return
    }
    overviewDismissed = true
  }

  function openOverview() {
    if (mode === 'system' && selected) {
      if (selectedPlanet) onSelectPlanet?.(null)
      detailDismissed = !detailDismissed
      return
    }
    if (!selected) {
      overviewDismissed = !overviewDismissed
      return
    }
    overviewDismissed = false
    detailDismissed = false
    onCloseSelected?.()
  }

  function enterSelectedSystem() {
    if (!selected || mode !== 'galaxy') return
    onEnterSystem?.(selected)
  }

  function onTitleDragDown(event) {
    panelDrag.onPointerDown(event)
  }
</script>

<header class="hud-top">
  <div class="brand">
    <div class="title">The Universe</div>
    <div class="subtitle">
      {locale === 'en' ? 'Interactive galaxy map' : 'Интерактивная карта галактики'}
    </div>
  </div>

  <div class="controls">
    <label class="search">
      <span class="sr-only">Поиск</span>
      <input
        bind:value={query}
        placeholder={locale === 'en' ? 'Search stars and worlds…' : 'Поиск звёзд и миров…'}
      />
      {#if results.length}
        <ul class="results">
          {#each results as entry}
            {@const meta = searchEntryMeta(entry)}
            <li>
              <button
                type="button"
                class:destroyed={meta.destroyed}
                onclick={() => onSearchSelect?.(entry)}
              >
                <strong>{searchResultLabel(entry, query, locale)}</strong>
                <span>
                  {meta.kindLabel}
                  {#if meta.destroyed}
                    · {locale === 'en' ? 'destroyed' : 'уничтожен'}
                  {/if}
                  {#if meta.polityName}
                    · {meta.polityName}
                  {/if}
                  {#if meta.host}
                    · {meta.host}
                  {/if}
                </span>
              </button>
            </li>
          {/each}
        </ul>
      {/if}
    </label>

    <select
      value={polityFilter}
      onchange={(event) => onPolityFilter?.(event.currentTarget.value)}
      aria-label="Polity filter"
    >
      <option value="">{locale === 'en' ? 'All polities' : 'Все державы'}</option>
      {#each galaxy?.polities || [] as polity}
        <option value={polity.stem}>{polityLabel(polity, locale)}</option>
      {/each}
    </select>

    <button type="button" class="ghost" onclick={() => onLocale?.(locale === 'ru' ? 'en' : 'ru')}>
      {locale === 'ru' ? 'EN' : 'RU'}
    </button>
    <button
      type="button"
      class="ghost"
      class:active={soundMuted}
      aria-pressed={soundMuted}
      aria-label={soundMuted
        ? (locale === 'en' ? 'Unmute anthems' : 'Включить звук')
        : (locale === 'en' ? 'Mute anthems' : 'Отключить звук')}
      onclick={() => onSoundMuted?.(!soundMuted)}
    >
      {soundMuted
        ? (locale === 'en' ? 'Sound: off' : 'Звук: выкл')
        : (locale === 'en' ? 'Sound: on' : 'Звук: вкл')}
    </button>
    <button type="button" class="ghost" onclick={() => onReset?.()}>
      {locale === 'en' ? 'Reset view' : 'Сброс'}
    </button>
    <button
      type="button"
      class="ghost"
      class:active={selected ? !detailDismissed : !overviewDismissed}
      aria-pressed={selected ? !detailDismissed : !overviewDismissed}
      onclick={openOverview}
    >
      {selectedPlanet
        ? (locale === 'en' ? 'Planet info' : 'Описание планеты')
        : mode === 'system' && selected
          ? (locale === 'en' ? 'System info' : 'Описание системы')
          : (locale === 'en' ? 'Galaxy overview' : 'Обзор галактики')}
    </button>
    {#if mode === 'galaxy'}
      <button
        type="button"
        class="ghost"
        class:active={showPoliticalMap}
        aria-pressed={showPoliticalMap}
        onclick={() => onPoliticalMap?.(!showPoliticalMap)}
      >
        {locale === 'en'
          ? `Political map: ${showPoliticalMap ? 'on' : 'off'}`
          : `Политкарта: ${showPoliticalMap ? 'вкл' : 'выкл'}`}
      </button>
    {/if}
    {#if mode === 'system'}
      <button
        type="button"
        class="ghost"
        class:active={bodiesPaused}
        aria-pressed={bodiesPaused}
        onclick={() => onBodiesPaused?.(!bodiesPaused)}
      >
        {bodiesPaused
          ? (locale === 'en' ? 'Resume orbits' : 'Запуск орбит')
          : (locale === 'en' ? 'Pause orbits' : 'Стоп орбит')}
      </button>
      <button type="button" class="primary" onclick={() => onBackToGalaxy?.()}>
        {locale === 'en' ? 'Galaxy view' : 'К галактике'}
      </button>
    {/if}
    <a
      class="channel-link"
      href="https://www.youtube.com/channel/UCVjyGi0umkVzu0wOcdKu-tg"
      target="_blank"
      rel="noopener noreferrer"
      aria-label={locale === 'en'
        ? 'Open TheUniverseOfStories YouTube channel'
        : 'Открыть YouTube-канал TheUniverseOfStories'}
    >
      {locale === 'en' ? 'Channel' : 'Канал'}
    </a>
    <UserMenu {user} {locale} {onLogin} {onProfile} {onAdmin} {onLogout} />
  </div>
</header>

<aside class="zoom-strip" aria-label={locale === 'en' ? 'Zoom' : 'Масштаб'}>
  <button
    type="button"
    class="zoom-btn"
    aria-label={locale === 'en' ? 'Zoom in' : 'Приблизить'}
    onclick={() => onZoomStep?.(1)}
  >
    +
  </button>
  <input
    class="zoom-range"
    type="range"
    min="0"
    max="1000"
    step="1"
    value={zoomSliderValue}
    aria-valuemin="0"
    aria-valuemax="1000"
    aria-valuenow={zoomSliderValue}
    aria-orientation="vertical"
    aria-label={locale === 'en' ? 'Zoom level' : 'Уровень зума'}
    oninput={(event) => onZoomNorm?.(Number(event.currentTarget.value) / 1000)}
  />
  <button
    type="button"
    class="zoom-btn"
    aria-label={locale === 'en' ? 'Zoom out' : 'Отдалить'}
    onclick={() => onZoomStep?.(-1)}
  >
    −
  </button>
</aside>

{#if panelVisible}
<aside
  class="panel"
  class:dragging={panelDragging}
  class:has-selection={!!selected}
  class:pass-through={panelPassThrough}
  style="transform: {panelTransform};{narrowViewport && selected && hudInset ? ` top:${hudInset}px;` : ''}"
>
  <div
    class="panel-head"
    role="presentation"
    title={locale === 'en' ? 'Drag to move' : 'Перетащите, чтобы переместить'}
    onpointerdown={onTitleDragDown}
  >
    <h2>
      {#if selectedPlanet}
        {locale === 'en' ? selectedPlanet.nameEn : selectedPlanet.nameRu}
      {:else if selected}
        {systemLabel(selected, locale)}
      {:else}
        {locale === 'en' ? 'Galaxy overview' : 'Обзор галактики'}
      {/if}
    </h2>
    <button
      type="button"
      class="close"
      aria-label={locale === 'en' ? 'Close panel' : 'Закрыть панель'}
      onclick={handleClosePanel}
    >
      ×
    </button>
  </div>
  {#if selected}
    {#if selectedPlanet}
      <p class="meta">
        {#if selectedPlanet.kind === 'satellite'}
          {locale === 'en' ? 'Natural satellite' : 'Естественный спутник'}
        {:else if selectedPlanetDestroyed}
          {locale === 'en' ? 'Destroyed world' : 'Уничтоженный мир'}
        {:else if selectedPlanet.inhabited}
          {locale === 'en' ? 'Inhabited world' : 'Обитаемый мир'}
        {:else}
          {locale === 'en' ? 'Uninhabited planet' : 'Необитаемая планета'}
        {/if}
        {#if selected}
          · {systemLabel(selected, locale)}
        {/if}
      </p>
      <dl>
        <div>
          <dt>{locale === 'en' ? 'Planet type' : 'Тип планеты'}</dt>
          <dd>{selectedPlanet.planetType || selectedPlanet.planetTypeKey || '—'}</dd>
        </div>
        {#if selectedPlanet.role}
          <div>
            <dt>{locale === 'en' ? 'Role' : 'Роль'}</dt>
            <dd>{selectedPlanet.role}</dd>
          </div>
        {/if}
        {#if selectedPlanet.kind === 'satellite' && (selectedPlanet.parentNameEn || selectedPlanet.parentNameRu)}
          <div>
            <dt>{locale === 'en' ? 'Parent planet' : 'Родительская планета'}</dt>
            <dd>
              {locale === 'en' ? selectedPlanet.parentNameEn : selectedPlanet.parentNameRu}
            </dd>
          </div>
        {/if}
        <div>
          <dt>{locale === 'en' ? 'Status' : 'Статус'}</dt>
          <dd class:destroyed={selectedPlanetDestroyed}>
            {#if selectedPlanetDestroyed}
              {locale === 'en' ? 'Destroyed' : 'Уничтожен'}
              {#if selectedPlanet.destroyedYear}
                · {selectedPlanet.destroyedYear} A.T.R.
              {/if}
            {:else if selectedPlanet.inhabited}
              {locale === 'en' ? 'Inhabited' : 'Обитаема'}
            {:else}
              {locale === 'en' ? 'Uninhabited' : 'Необитаема'}
            {/if}
          </dd>
        </div>
        {#if selectedPlanetDestroyed}
          <div>
            <dt>{locale === 'en' ? 'Cause' : 'Причина'}</dt>
            <dd>
              {locale === 'en'
                ? 'Miradin Planet-Killer Battery (Void beam via portal)'
                : 'Батарея планетарного луча Мирадина (луч из Воида через портал)'}
            </dd>
          </div>
        {/if}
      </dl>
      {#if selectedPlanet.satellites?.length}
        <h3>{locale === 'en' ? 'Natural satellites' : 'Естественные спутники'}</h3>
        <ul class="worlds">
          {#each selectedPlanet.satellites as satellite}
            <li>
              <button
                type="button"
                class="world-link"
                onclick={() =>
                  onSelectPlanet?.({
                    id: `${selectedPlanet.id}:satellite:${satellite.token || satellite.nameEn}`,
                    kind: 'satellite',
                    inhabited: false,
                    token: satellite.token || '',
                    nameEn: satellite.nameEn,
                    nameRu: satellite.nameRu,
                    planetType: satellite.planetType,
                    planetTypeKey: satellite.planetTypeKey || 'moon',
                    role: satellite.role || '',
                    parentId: selectedPlanet.id,
                    parentNameEn: selectedPlanet.nameEn,
                    parentNameRu: selectedPlanet.nameRu,
                    satellites: [],
                  })}
              >
                <strong>{locale === 'en' ? satellite.nameEn : satellite.nameRu}</strong>
                <span>{satellite.planetType}</span>
              </button>
            </li>
          {/each}
        </ul>
      {/if}
      <button type="button" class="ghost back-system" onclick={() => onSelectPlanet?.(null)}>
        {locale === 'en' ? 'Back to system' : 'К системе'}
      </button>
      <p class="hint">
        {locale === 'en'
          ? 'Click empty space or Back to return to the system dossier.'
          : 'Клик по пустому месту или «К системе» возвращает к карточке системы.'}
      </p>
    {:else}
      <p class="meta polity-meta">
        {#if selected.kind !== 'junction' && systemSignature(selected)}
          {systemSignature(selected)}
        {/if}
        {#if selectedPolity}
          {selected.kind !== 'junction' && systemSignature(selected) ? ' · ' : ''}{polityLabel(selectedPolity, locale)}
        {:else if selected.stem}
          {selected.kind !== 'junction' && systemSignature(selected) ? ' · ' : ''}{selected.stem}
        {/if}
      </p>
      {#if mode === 'galaxy'}
        <button type="button" class="primary enter-system" onclick={enterSelectedSystem}>
          {locale === 'en' ? 'Enter system' : 'Войти в систему'}
        </button>
      {/if}
      {#if canEditOwner || selected?.stem}
        <div class="owner">
          <span class="owner-label">
            {#if selectedFlagUrl && !flagBroken}
              <span class="polity-flag-frame">
                <img
                  class="polity-flag"
                  src={selectedFlagUrl}
                  alt={selectedPolity ? polityLabel(selectedPolity, locale) : selected.stem}
                  loading="lazy"
                  decoding="async"
                  onerror={() => {
                    flagBroken = true
                  }}
                />
              </span>
            {/if}
            {locale === 'en' ? 'Owner polity' : 'Держава-владелец'}
          </span>
          {#if canEditOwner}
            <select
              value={selected.stem || ''}
              disabled={ownerSaving}
              onchange={(event) => onOwnerChange?.(selected, event.currentTarget.value)}
              aria-label={locale === 'en' ? 'Owner polity' : 'Держава-владелец'}
            >
              {#if !selected.stem}
                <option value="" disabled>
                  {locale === 'en' ? 'Not assigned' : 'Не назначена'}
                </option>
              {/if}
              {#each galaxy?.polities || [] as polity}
                <option value={polity.stem}>{polityLabel(polity, locale)}</option>
              {/each}
            </select>
            {#if ownerSaving}
              <small>{locale === 'en' ? 'Saving…' : 'Сохранение…'}</small>
            {:else if ownerError}
              <small class="error">{ownerError}</small>
            {/if}
          {:else}
            <div class="owner-value">
              {selectedPolity ? polityLabel(selectedPolity, locale) : selected.stem}
            </div>
          {/if}
        </div>
      {/if}
      {#if detail}
        <dl>
          <div>
            <dt>{locale === 'en' ? 'Object' : 'Объект'}</dt>
            <dd>
              {#if detail.kind === 'black_hole'}
                {locale === 'en' ? 'Black hole system' : 'Система чёрной дыры'}
              {:else if detail.kind === 'well'}
                {locale === 'en' ? 'Galactic core' : 'Галактическое ядро'}
              {:else if detail.kind === 'junction'}
                {locale === 'en' ? 'Hypercorridor junction' : 'Стык гиперкоридоров'}
              {:else}
                {locale === 'en' ? 'Star system' : 'Звёздная система'}
              {/if}
            </dd>
          </div>
          <div>
            <dt>
              {detail.kind === 'junction'
                ? (locale === 'en' ? 'Node type' : 'Тип узла')
                : (locale === 'en' ? 'Star / hole type' : 'Тип звезды / дыры')}
            </dt>
            <dd>{detail.starType}</dd>
          </div>
          {#if detail.sectorNameEn}
            <div>
              <dt>{locale === 'en' ? 'Sector' : 'Сектор'}</dt>
              <dd>{detail.sectorNameEn}</dd>
            </div>
          {/if}
          <div>
            <dt>{locale === 'en' ? 'Inhabited worlds' : 'Обитаемые миры'}</dt>
            <dd>{detail.worlds?.length || 0}</dd>
          </div>
          <div>
            <dt>{locale === 'en' ? 'Uninhabited bodies' : 'Необитаемые тела'}</dt>
            <dd>{detail.uninhabited?.length || 0}</dd>
          </div>
        </dl>

        {#if detail.worlds?.length}
          <h3>{locale === 'en' ? 'Named worlds' : 'Именованные миры'}</h3>
          <ul class="worlds">
            {#each detail.worlds as world}
              <li>
                <button
                  type="button"
                  class="world-link"
                  class:destroyed={worldDestroyed(world)}
                  onclick={() =>
                    onSelectPlanet?.({
                      id: `world:${world.token || world.nameEn}`,
                      kind: 'world',
                      inhabited: !worldDestroyed(world),
                      destroyed: worldDestroyed(world),
                      destroyedYear: world.destroyedYear || null,
                      destroyedCause: world.destroyedCause || null,
                      token: world.token || '',
                      nameEn: world.nameEn,
                      nameRu: world.nameRu,
                      planetType: world.planetType,
                      planetTypeKey: world.planetTypeKey || 'continental',
                      role: world.role || '',
                      satellites: world.satellites || [],
                    })}
                >
                  <strong>{locale === 'en' ? world.nameEn : world.nameRu}</strong>
                  <span>
                    {worldDestroyed(world)
                      ? (locale === 'en' ? 'Destroyed' : 'Уничтожен')
                      : world.planetType}
                  </span>
                </button>
              </li>
            {/each}
          </ul>
        {/if}

        {#if detail.worlds?.some((world) => world.satellites?.length)}
          <h3>{locale === 'en' ? 'Natural satellites' : 'Естественные спутники'}</h3>
          <ul class="worlds">
            {#each detail.worlds as world}
              {#each world.satellites || [] as satellite}
                <li>
                  <button
                    type="button"
                    class="world-link"
                    onclick={() =>
                      onSelectPlanet?.({
                        id: `world:${world.token || world.nameEn}:satellite:${satellite.token || satellite.nameEn}`,
                        kind: 'satellite',
                        inhabited: false,
                        token: satellite.token || '',
                        nameEn: satellite.nameEn,
                        nameRu: satellite.nameRu,
                        planetType: satellite.planetType,
                        planetTypeKey: satellite.planetTypeKey || 'moon',
                        role: satellite.role || '',
                        parentId: `world:${world.token || world.nameEn}`,
                        parentNameEn: world.nameEn,
                        parentNameRu: world.nameRu,
                        satellites: [],
                      })}
                  >
                    <strong>{locale === 'en' ? satellite.nameEn : satellite.nameRu}</strong>
                    <span>{satellite.planetType}</span>
                  </button>
                </li>
              {/each}
            {/each}
          </ul>
        {/if}

        {#if detail.uninhabited?.length}
          <h3>{locale === 'en' ? 'Uninhabited planets' : 'Необитаемые планеты'}</h3>
          <ul class="worlds">
            {#each detail.uninhabited as body}
              <li>
                <button
                  type="button"
                  class="world-link"
                  onclick={() =>
                    onSelectPlanet?.({
                      id: `uninhabited:${body.token || body.nameEn}`,
                      kind: 'uninhabited',
                      inhabited: false,
                      token: body.token || '',
                      nameEn: body.nameEn,
                      nameRu: body.nameRu,
                      planetType: body.planetType,
                      planetTypeKey: body.planetTypeKey || 'barren',
                      role: body.role || '',
                      satellites: body.satellites || [],
                    })}
                >
                  <strong>{locale === 'en' ? body.nameEn : body.nameRu}</strong>
                  <span>{body.planetType}</span>
                </button>
              </li>
            {/each}
          </ul>
        {/if}

        {#if detail.features?.length}
          <h3>{locale === 'en' ? 'System features' : 'Особенности системы'}</h3>
          <ul class="worlds">
            {#each detail.features as feature}
              <li>
                <strong>{locale === 'en' ? feature.nameEn : feature.nameRu}</strong>
                <span>{feature.feature}</span>
              </li>
            {/each}
          </ul>
        {/if}

        {#if detail.kind === 'junction'}
          <p class="hint">
            {locale === 'en'
              ? 'No star or planets: hypercorridors intersect here. Asteroid belts may be present.'
              : 'Здесь нет звезды и планет: в этой точке стыкуются гиперкоридоры. Возможны астероидные пояса.'}
          </p>
        {:else if detail.kind === 'black_hole' || detail.kind === 'well'}
          <p class="hint">
            {locale === 'en'
              ? 'This system has no counted worlds — only the black hole itself.'
              : 'В этой системе нет учтённых миров — только сама чёрная дыра.'}
          </p>
        {/if}
      {:else}
        <p class="hint">{locale === 'en' ? 'Loading system dossier…' : 'Загрузка карточки системы…'}</p>
      {/if}
      <p class="hint">
        {mode === 'system'
          ? (locale === 'en'
              ? 'Click a planet in the system view to open its dossier.'
              : 'Кликните планету в виде системы, чтобы открыть её карточку.')
          : (locale === 'en'
              ? 'Double-tap a star, black hole, or junction to enter its system — or use Enter system.'
              : 'Двойной тап по звезде, чёрной дыре или стыку открывает систему — или нажмите «Войти в систему».')}
      </p>
    {/if}
  {:else}
    <p class="meta">
      {Number(galaxy?.meta?.systemCount) || (galaxy?.systems ?? []).length}
      {locale === 'en' ? 'systems' : 'систем'} ·
      {Number(galaxy?.meta?.edgeCountDisplay) || (galaxy?.edgesDisplay ?? []).length}
      {locale === 'en' ? 'lanes' : 'коридоров'}
    </p>
    <p class="hint">
      {locale === 'en'
        ? 'Drag to orbit, scroll to zoom, click to select.'
        : 'Тяните для орбиты, колёсико — зум, клик — выбор.'}
    </p>
  {/if}
</aside>
{/if}

<style>
  .hud-top,
  .panel,
  .zoom-strip {
    position: absolute;
    z-index: 5;
    color: #e8eef8;
    font-family: 'Segoe UI', 'Trebuchet MS', sans-serif;
    pointer-events: none;
  }

  .hud-top {
    top: 1rem;
    left: 1rem;
    right: 1rem;
    z-index: 20;
    display: flex;
    gap: 1rem;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
  }

  .zoom-strip {
    top: 50%;
    left: 0.85rem;
    z-index: 18;
    transform: translateY(-50%);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.45rem;
    padding: 0.45rem 0.35rem;
    border-radius: 999px;
    background: rgba(6, 10, 22, 0.72);
    border: 1px solid rgba(170, 200, 255, 0.22);
    backdrop-filter: blur(10px);
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
    pointer-events: auto;
  }

  .zoom-btn {
    width: 1.7rem;
    height: 1.7rem;
    padding: 0;
    border-radius: 999px;
    border: 1px solid rgba(170, 200, 255, 0.28);
    background: rgba(8, 14, 28, 0.92);
    color: #d7e4ff;
    font-size: 1.05rem;
    line-height: 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  .zoom-btn:hover {
    border-color: rgba(190, 220, 255, 0.6);
    color: #fff;
  }

  .zoom-range {
    writing-mode: vertical-lr;
    direction: rtl;
    -webkit-appearance: slider-vertical;
    appearance: slider-vertical;
    width: 1.1rem;
    height: min(38vh, 16rem);
    padding: 0;
    margin: 0;
    accent-color: #7eb6ff;
    cursor: pointer;
    background: transparent;
  }

  .brand,
  .controls,
  .channel-link,
  .panel,
  .search,
  .results,
  button,
  select,
  input {
    pointer-events: auto;
  }

  .title {
    font-size: 1.35rem;
    letter-spacing: 0.04em;
    font-weight: 700;
    text-shadow: 0 2px 18px rgba(0, 0, 0, 0.65);
  }

  .subtitle,
  .meta,
  .hint,
  .worlds span,
  .results span {
    color: #9bb0d0;
  }

  .controls {
    display: flex;
    gap: 0.55rem;
    flex-wrap: wrap;
    justify-content: flex-end;
    min-width: 0;
  }

  .search {
    position: relative;
    z-index: 50;
    min-width: min(320px, 70vw);
    max-width: 100%;
  }

  input,
  select,
  button,
  .channel-link {
    box-sizing: border-box;
    border: 1px solid rgba(170, 200, 255, 0.25);
    background: rgba(8, 14, 28, 0.82);
    color: inherit;
    border-radius: 10px;
    padding: 0.55rem 0.8rem;
    font: inherit;
  }

  .channel-link {
    display: inline-flex;
    align-items: center;
    text-decoration: none;
  }

  input {
    width: 100%;
  }

  button {
    cursor: pointer;
  }

  button.primary {
    background: linear-gradient(180deg, #3d6dff, #2448b8);
    border-color: transparent;
  }

  button.ghost:hover,
  button.ghost.active,
  .channel-link:hover,
  select:hover,
  input:focus {
    border-color: rgba(190, 220, 255, 0.55);
  }

  .results {
    position: absolute;
    z-index: 60;
    top: calc(100% + 0.35rem);
    left: 0;
    right: 0;
    margin: 0;
    padding: 0.35rem;
    list-style: none;
    background: rgba(8, 14, 28, 0.98);
    border: 1px solid rgba(170, 200, 255, 0.2);
    border-radius: 12px;
    max-height: 280px;
    overflow: auto;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.55);
  }

  .results button {
    width: 100%;
    display: flex;
    justify-content: space-between;
    gap: 0.75rem;
    background: transparent;
    border: 0;
    border-radius: 8px;
    text-align: left;
  }

  .results button:hover {
    background: rgba(70, 110, 180, 0.25);
  }

  .panel {
    top: 6.5rem;
    right: 1rem;
    width: min(320px, calc(100vw - 2rem));
    padding: 1rem 1.1rem;
    border-radius: 16px;
    background: linear-gradient(180deg, rgba(10, 16, 32, 0.88), rgba(8, 12, 24, 0.72));
    border: 1px solid rgba(170, 200, 255, 0.18);
    backdrop-filter: blur(10px);
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35);
    /* Above HUD controls so card title/drag wins over overlapping menu buttons. */
    z-index: 40;
  }

  .panel-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.65rem;
    position: sticky;
    top: 0;
    z-index: 1;
    margin: -0.15rem -0.15rem 0.35rem;
    padding: 0.35rem 0.15rem 0.45rem;
    background: linear-gradient(180deg, rgba(10, 16, 32, 0.98), rgba(10, 16, 32, 0.88));
    cursor: grab;
    touch-action: none;
    user-select: none;
    -webkit-user-select: none;
  }

  .panel.dragging,
  .panel.dragging .panel-head {
    cursor: grabbing;
  }

  .panel.dragging {
    z-index: 40;
  }

  .panel.pass-through,
  .panel.pass-through * {
    pointer-events: none !important;
  }

  .enter-system {
    width: 100%;
    margin: 0.55rem 0 0.15rem;
  }

  .polity-meta {
    margin: 0.15rem 0 0.1rem;
  }

  .polity-flag-frame {
    display: inline-grid;
    place-items: center;
    flex: 0 0 auto;
    margin: 0;
    padding: 0.2rem;
    border-radius: 0.4rem;
    border: 1px solid rgba(170, 200, 255, 0.28);
    background:
      linear-gradient(180deg, rgba(18, 28, 48, 0.92), rgba(8, 12, 24, 0.88)),
      rgba(6, 10, 22, 0.7);
    box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.04);
  }

  .polity-flag {
    display: block;
    width: 1.85rem;
    aspect-ratio: 2 / 3;
    height: auto;
    object-fit: contain;
    object-position: center center;
    border-radius: 0.2rem;
    background: transparent;
  }

  .owner-label {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
  }

  .owner-value {
    width: 100%;
    text-transform: none;
    letter-spacing: normal;
    color: #e8eef8;
    padding: 0.45rem 0.65rem;
    border-radius: 0.45rem;
    border: 1px solid rgba(170, 200, 255, 0.22);
    background: rgba(8, 14, 28, 0.72);
  }

  .panel-head h2 {
    margin: 0;
    flex: 1;
    min-width: 0;
    line-height: 1.25;
  }

  .close {
    flex: 0 0 auto;
    width: 2rem;
    height: 2rem;
    padding: 0;
    border-radius: 999px;
    border: 1px solid rgba(170, 200, 255, 0.28);
    background: rgba(8, 14, 28, 0.9);
    color: #d7e4ff;
    font-size: 1.35rem;
    line-height: 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  .close:hover {
    border-color: rgba(190, 220, 255, 0.6);
    color: #fff;
  }

  .panel h2,
  .panel h3 {
    margin: 0 0 0.35rem;
  }

  .panel h3 {
    margin-top: 0.9rem;
    font-size: 0.95rem;
  }

  .owner {
    display: grid;
    gap: 0.35rem;
    margin: 0.75rem 0 0;
    font-size: 0.82rem;
    color: #8ea4c7;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }

  .owner select {
    width: 100%;
    text-transform: none;
    letter-spacing: normal;
    color: #e8eef8;
  }

  .owner small {
    text-transform: none;
    letter-spacing: normal;
    color: #9bb0d0;
  }

  .owner .error {
    color: #ff8f8f;
  }

  dl {
    display: grid;
    gap: 0.45rem;
    margin: 0.8rem 0 0;
  }

  dt {
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #8ea4c7;
  }

  dd {
    margin: 0.1rem 0 0;
  }

  .worlds {
    list-style: none;
    margin: 0.4rem 0 0;
    padding: 0;
    display: grid;
    gap: 0.35rem;
  }

  .worlds li {
    display: flex;
    justify-content: space-between;
    gap: 0.75rem;
    font-size: 0.92rem;
  }

  .world-link {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.75rem;
    width: 100%;
    margin: 0;
    padding: 0.2rem 0;
    border: 0;
    background: transparent;
    color: inherit;
    font: inherit;
    text-align: left;
    cursor: pointer;
  }

  .world-link:hover strong {
    color: #d7ecff;
    text-decoration: underline;
  }

  .world-link.destroyed strong,
  .world-link.destroyed span,
  .results button.destroyed strong,
  .results button.destroyed span,
  dd.destroyed {
    color: #ffb0b0;
  }

  .world-link.destroyed span {
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-size: 0.78em;
  }

  .back-system {
    width: 100%;
    margin-top: 0.75rem;
  }

  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    border: 0;
  }

  @media (max-width: 820px) {
    .hud-top {
      z-index: 20;
    }

    .zoom-strip {
      left: 0.45rem;
      padding: 0.35rem 0.25rem;
      gap: 0.35rem;
    }

    .zoom-range {
      height: min(30vh, 11rem);
    }

    .zoom-btn {
      width: 1.5rem;
      height: 1.5rem;
    }

    .panel {
      right: 0.9rem;
      left: 0.9rem;
      width: auto;
      padding-top: 0.85rem;
      z-index: 40;
    }

    /* Overview stays a compact centered card. */
    .panel:not(.has-selection) {
      top: 50%;
      bottom: auto;
      max-height: min(46vh, calc(100dvh - 11rem - env(safe-area-inset-bottom, 0px)));
      overflow: auto;
    }

    /* System dossier sits below the measured top HUD. */
    .panel.has-selection {
      top: calc(10.5rem + env(safe-area-inset-top, 0px));
      bottom: calc(4.6rem + env(safe-area-inset-bottom, 0px));
      max-height: none;
      overflow: auto;
    }

    .panel-head {
      margin-top: 0;
      padding-top: 0.2rem;
    }

    .panel-head h2 {
      font-size: 1.05rem;
    }
  }
</style>
