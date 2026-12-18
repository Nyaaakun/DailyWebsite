
export interface Feature {
  key: string
  label: string
  path: string
  icon: string
}

export const features: Feature[] = [
  {
    key: 'news',
    label: '新聞',
    path: '/news',
    icon: 'M4 5h13v14H6a2 2 0 0 1-2-2V5Zm13 4h3v8a2 2 0 0 1-2 2M8 9h5M8 13h5M8 17h3',
  },
  {
    key: 'anime',
    label: '動畫',
    path: '/anime',
    icon: 'M3 6h18v12H3zM8 3l4 3 4-3M10 10v4l3.5-2z',
  },
  {
    key: 'acg',
    label: 'ACG',
    path: '/acg',
    icon: 'M4 5h16v15H4zM4 9h16M8 3v4M16 3v4M8 13h3M8 16h6',
  },
]

export const homeIcon = 'M3 11 12 4l9 7M5 10v10h5v-6h4v6h5V10'

export function featureByKey(key: string): Feature | undefined {
  return features.find((f) => f.key === key)
}
