<script setup>
import { computed } from 'vue'

const props = defineProps({
  compounds: { type: Array, required: true },
  segments: { type: Array, default: () => [] },
})
// Only the named demonstration compounds have curated drawings. Unknowns stay text.
const structures = new Map([['苯甲醇', 'alcohol'], ['苯甲醛', 'aldehyde'], ['肉桂酸', 'acid']])
const drawings = computed(() => props.compounds.every(n => structures.has(n)))
</script>

<template>
  <div class="scheme-map">
    <ol class="chain" :class="{ long: compounds.length > 3, named: !drawings }" aria-label="反应路径">
      <li v-for="(name, i) in compounds" :key="i">
        <div class="molecule">
          <svg v-if="drawings" class="formula" viewBox="0 0 174 103" fill="none" :aria-label="name + '结构示意'" role="img">
            <g :transform="structures.get(name) === 'acid' ? undefined : 'translate(18 -5)'">
              <g stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <path d="M18 52 40.5 39 63 52V78L40.5 91 18 78Z M23 55 40.5 45 M58 55V75 M40.5 85 23 75 M63 52 85.5 39"/>
                <path v-if="structures.get(name) === 'acid'" d="M85.5 39 108 52 130.5 39 146 48 M85 44.5 103 55 M128 40V23 M133 40V23"/>
                <path v-else-if="structures.get(name) === 'aldehyde'" d="M85.5 39 101 48 M85.5 44.5 99 52.5"/>
                <path v-else d="M85.5 39 101 48"/>
              </g>
              <g fill="var(--oxygen,#d33f53)" font-size="16" font-weight="600" font-family="Arial,sans-serif">
                <template v-if="structures.get(name) === 'acid'"><text x="124.5" y="19">O</text><text x="148" y="58">OH</text></template>
                <text v-else x="103" y="58">{{ structures.get(name) === 'aldehyde' ? 'O' : 'OH' }}</text>
              </g>
            </g>
          </svg>
          <strong>{{ name }}</strong>
          <small v-if="segments.length">{{ !i ? '起始原料' : i === compounds.length - 1 ? '目标产物' : '中间产物 ' + i }}</small>
        </div>
        <div v-if="i" class="connector">
          <span v-if="segments.length" :title="segments[i-1].yield_">{{ segments[i-1].yield_ || '收率未知' }}</span>
          <svg viewBox="0 0 66 14" fill="none" aria-hidden="true"><path d="M1 7h63m-7-5 7 5-7 5" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" /></svg>
        </div>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.scheme-map { container-type:inline-size; width:100%; min-width:0; color:inherit }
.chain { --link:clamp(60px,12cqw,112px); display:flex; align-items:stretch; list-style:none; gap:var(--link); padding:0 2.5% }
li { position:relative; display:grid; min-width:0; flex:1 1 0; text-align:center; align-items:center }
.molecule { min-width:0; display:grid; justify-items:center; gap:1px }
.formula { display:block; width:100%; max-width:166px; margin-bottom:4px }
strong { font-size:15px; line-height:1.5; font-weight:650; overflow-wrap:anywhere; max-width:100% }
small { font-size:12px; color:var(--text-light) }
.connector { display:flex; align-items:center; justify-content:center; position:absolute; color:var(--map-arrow,var(--primary)); width:var(--link); left:calc(-1 * var(--link)); top:32%; transform:translateY(-50%) }
.connector svg { width:78%; max-width:85px }
.connector span { position:absolute; bottom:100%; line-height:1.25; font-size:13px; font-weight:650; white-space:nowrap; max-width:100%; overflow:hidden; text-overflow:ellipsis }
.named .connector { top:50% }
.long { flex-direction:column; gap:36px }
.long .connector { top:-36px; left:0; width:100%; height:36px; transform:none }
.long .connector svg { width:30px; transform:rotate(90deg) }
.long .connector span { left:calc(50% + 20px); bottom:auto; max-width:calc(50% - 20px) }
@container (max-width:440px){
  .chain:not(.long) { --link:13cqw; padding:0 }
  strong { font-size:13px }
  small { font-size:11px }
  .connector span { font-size:11px }
  .formula { margin-bottom:3px }
}
@container (max-width:350px){
  .chain:has(small) { flex-direction:column; gap:38px }
  .chain:has(small) .molecule { display:flex; justify-content:center; flex-wrap:wrap; column-gap:10px }
  .chain:has(small) .formula { max-width:92px }
  .chain:has(small) .connector { top:-38px; left:0; width:100%; height:38px; transform:none }
  .chain:has(small) .connector svg { width:28px; transform:rotate(90deg) }
  .chain:has(small) .connector span { left:calc(50% + 18px); bottom:auto; max-width:calc(50% - 18px) }
}
</style>
