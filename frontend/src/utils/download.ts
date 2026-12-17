import { API_BASE } from '@/api/http'

export function downloadFile(path: string, filename?: string) {
  const url = API_BASE + path
  // #ifdef H5
  const link = document.createElement('a')
  link.href = url
  link.target = '_blank'
  if (filename) link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  // #endif
  // #ifndef H5
  uni.downloadFile({
    url,
    success: (res: any) => {
      if (res.statusCode === 200 && res.tempFilePath) {
        uni.openDocument({
          filePath: res.tempFilePath,
          showMenu: true,
          fail: () => uni.showToast({ title: '无法打开文件', icon: 'none' }),
        })
      } else {
        uni.showToast({ title: '下载失败', icon: 'none' })
      }
    },
    fail: () => uni.showToast({ title: '下载失败', icon: 'none' }),
  })
  // #endif
}
