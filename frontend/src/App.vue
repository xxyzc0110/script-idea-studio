<script setup lang="ts">
import { onLaunch } from '@dcloudio/uni-app'

onLaunch(() => {
  console.log('剧本思路工坊启动')
})
</script>

<style>
page {
  background: #f4f1ea;
  color: #22201c;
  font-family: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 28rpx;
  line-height: 1.6;
}
.page-wrap { padding: 24rpx; padding-bottom: 120rpx; }
.page { padding: 24rpx; }
.card {
  background: #fffdf9;
  border: 2rpx solid #e6dfd2;
  border-radius: 20rpx;
  padding: 24rpx;
  margin-bottom: 20rpx;
  box-shadow: 0 4rpx 14rpx rgba(60, 45, 20, 0.05);
}
.card-title {
  font-size: 32rpx;
  font-weight: 700;
  margin-bottom: 12rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.muted { color: #8a8172; }
.small { font-size: 24rpx; }
.mini { font-size: 22rpx; }
.row { display: flex; align-items: center; gap: 16rpx; }
.row-between { display: flex; align-items: center; justify-content: space-between; }
.wrap { flex-wrap: wrap; }
.grow { flex: 1; min-width: 0; }
.gap8 { gap: 8rpx; }
.mt8 { margin-top: 8rpx; }
.mt16 { margin-top: 16rpx; }
.mb8 { margin-bottom: 8rpx; }
.mb16 { margin-bottom: 16rpx; }
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 14rpx 28rpx;
  border-radius: 14rpx;
  background: #2f5d50;
  color: #fff;
  font-size: 26rpx;
  font-weight: 600;
  line-height: 1.2;
}
.btn:active { opacity: 0.8; }
.btn.primary { background: #b6492e; }
.btn.ghost { background: transparent; color: #2f5d50; border: 2rpx solid #2f5d50; }
.btn.plain { background: #efe9dd; color: #3a352c; }
.btn.danger { background: #a33a2d; }
.btn.sm { padding: 8rpx 18rpx; font-size: 22rpx; border-radius: 10rpx; }
.btn.block { display: flex; width: 100%; box-sizing: border-box; }
.btn.disabled { opacity: 0.45; pointer-events: none; }
.chip {
  display: inline-flex;
  align-items: center;
  padding: 4rpx 14rpx;
  border-radius: 999rpx;
  background: #efe9dd;
  color: #5c5447;
  font-size: 22rpx;
  margin: 0 8rpx 8rpx 0;
}
.chip.accent { background: #f7e3d8; color: #b6492e; }
.chip.green { background: #dfeee8; color: #2f5d50; }
.chip.warn { background: #f6ead0; color: #8a6414; }
.input, .textarea {
  width: 100%;
  box-sizing: border-box;
  background: #fffdf9;
  border: 2rpx solid #ddd5c6;
  border-radius: 12rpx;
  padding: 14rpx 18rpx;
  font-size: 27rpx;
  color: #22201c;
}
.input { height: 76rpx; }
.textarea { min-height: 140rpx; width: 100%; padding: 14rpx 18rpx; }
.textarea.tall { min-height: 280rpx; }
.field { margin-bottom: 18rpx; }
.field-label { font-size: 24rpx; color: #7a7162; margin-bottom: 6rpx; display: block; }
.tabs {
  display: flex;
  gap: 10rpx;
  overflow-x: auto;
  padding: 16rpx 20rpx;
  background: #fbf8f2;
  border-bottom: 2rpx solid #e6dfd2;
  position: sticky;
  top: 0;
  z-index: 10;
  white-space: nowrap;
}
.tab {
  flex-shrink: 0;
  padding: 10rpx 22rpx;
  border-radius: 999rpx;
  color: #6a6255;
  font-size: 26rpx;
  border: 2rpx solid transparent;
}
.tab.active { background: #2f5d50; color: #fff; }
.mask {
  position: fixed;
  left: 0;
  top: 0;
  right: 0;
  bottom: 0;
  background: rgba(20, 18, 14, 0.55);
  z-index: 999;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}
.sheet {
  width: 100%;
  max-height: 86vh;
  background: #fbf8f2;
  border-radius: 28rpx 28rpx 0 0;
  padding: 28rpx;
  overflow-y: auto;
  box-sizing: border-box;
}
.sheet-title {
  font-size: 32rpx;
  font-weight: 700;
  margin-bottom: 20rpx;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.empty-box {
  padding: 60rpx 20rpx;
  text-align: center;
  color: #9a917f;
}
.divider { height: 2rpx; background: #ece6da; margin: 16rpx 0; }
</style>

