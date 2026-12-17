<template>
  <view class="mask" @tap="emit('close')">
    <view class="sheet" @tap.stop>
      <view class="sheet-title">
        <text>{{ title }}</text>
        <text class="muted small" @tap="emit('close')">关闭</text>
      </view>
      <slot />
    </view>
  </view>
</template>

<script setup lang="ts">
defineProps<{ title: string }>()
const emit = defineEmits(['close'])
</script>
