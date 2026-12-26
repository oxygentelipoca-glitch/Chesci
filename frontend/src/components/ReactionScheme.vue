<script setup>
import ReactionMap from './ReactionMap.vue'
</script>

<template>
  <figure class="scheme" aria-label="化学反应结构式">
    <ReactionMap :compounds="['苯甲醛', '肉桂酸']" />
  </figure>
</template>

<style scoped>
.scheme { width:100%; color:inherit; --map-arrow:#97c5ff; --oxygen:#8ae4f8 }
</style>
