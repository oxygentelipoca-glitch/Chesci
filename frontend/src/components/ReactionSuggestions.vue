<script setup>
import { computed } from 'vue'

const props = defineProps({ items: { type: Array, required: true } })
defineEmits(['select', 'dismiss'])

// Different routes to the same product should offer a single search target.
const suggestions = computed(() => {
  const targets = new Map()
  for (const item of props.items) {
    const byId = item.match_field === 'cas_registry_id' && item.cas_registry_id
    const names = item.product_names?.length ? item.product_names : [item.products_text || item.product_smiles || item.cas_registry_id]
    const equation = item.equation_zh || [item.reactants_text, item.products_text].filter(Boolean).join(' → ')
    for (const target of byId ? [byId] : names) {
      if (target && !targets.has(target)) targets.set(target, equation)
    }
  }
  return [...targets].slice(0, 6)
})
</script>

<template>
  <div v-if="suggestions.length" class="suggestions" aria-label="匹配的产物">
    <span>填入目标</span>
    <button v-for="[target, equation] in suggestions" :key="target" type="button"
      :title="equation" @click="$emit('select', target)">{{ target }}</button>
    <button type="button" class="dismiss" @click="$emit('dismiss')">收起</button>
  </div>
</template>

<style scoped>
.suggestions { display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin:10px 0 14px; color:var(--text-light); font-size:12px }
button { padding:5px 11px; max-width:100%; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; border:1px solid var(--border); border-radius:6px; color:var(--primary); background:var(--card); font-size:13px; cursor:pointer }
button:hover { background:var(--primary-pale); border-color:var(--primary-light) }
.dismiss { margin-left:auto; background:none; border-color:transparent; color:var(--text-light) }
</style>
