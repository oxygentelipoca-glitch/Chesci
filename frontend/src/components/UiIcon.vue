<script setup>
defineProps({ name: { type: String, required: true }, size: { type: Number, default: 18 } })
const lines = {
  home: 'M3 4a1 1 0 0 1 1-1h6v8H3zM14 3h6a1 1 0 0 1 1 1v4h-7zM3 15h7v6H4a1 1 0 0 1-1-1zM14 12h7v8a1 1 0 0 1-1 1h-6z',
  route: 'M8 6a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0ZM8 6h9a3 3 0 0 1 0 6H7a3 3 0 0 0 0 6h13m-4-4 4 4-4 4',
  graph: 'M14.5 5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0ZM7 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0ZM22 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0ZM10.7 7.2l-5 8.6m7.6-8.6 5 8.6M7 18h10',
  book: 'M12 6C9 4 6 4 2 4v15c4 0 7 0 10 2 3-2 6-2 10-2V4c-4 0-7 0-10 2Zm0 0v15M5.5 8.5l3 .5m7 0 3-.5',
  flask: 'M9 3h6M10 3v7L4 19a1.4 1.4 0 0 0 1.2 2h13.6a1.4 1.4 0 0 0 1.2-2l-6-9V3M7 15c3-2 7 2 10 0',
  exit: 'M10 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h5m-1-8h12m-4-4 4 4-4 4',
  panel: 'M4 4h16a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1ZM9 4v16',
  arrow: 'M3 12h18m-5-5 5 5-5 5',
  down: 'm6 9 6 6 6-6',
  import: 'M12 16V3m-5 5 5-5 5 5M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4',
  export: 'M12 3v12m-5-5 5 5 5-5M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4',
  pen: 'm4 16 12-12 4 4-12 12-5 1zM13 7l4 4m-4 10h8',
  filter: 'M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0Zm6 10a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z',
  database: 'M3.5 6a8.5 3.3 0 1 1 17 0 8.5 3.3 0 1 1-17 0Zm0 0v12a8.5 3.3 0 0 0 17 0V6m-17 6a8.5 3.3 0 0 0 17 0',
  search: 'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0Zm-2 5.5 5 5',
  check: 'm5 12 4 4L19 6',
  info: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0Zm-9 4v-5m0-3v.1',
  close: 'M6 6l12 12m0-12L6 18',
  file: 'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h4',
  swap: 'M3 8h17l-4-4m5 12H4l4 4',
  clock: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2',
  layers: 'm2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5',
}
</script>

<template>
  <svg :width="size" :height="size" class="ui-icon" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" fill="none" aria-hidden="true">
    <path :d="lines[name]" />
  </svg>
</template>

<style scoped>
.ui-icon { vertical-align:middle; flex:none }
</style>
