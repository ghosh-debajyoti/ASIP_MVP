import { MediaFilterParams } from '../types/media'

export function buildMediaListEndpoint(params?: MediaFilterParams): string {
  const query = new URLSearchParams()
  if (params?.search?.trim()) query.append('search', params.search.trim())
  if (params?.category && params.category !== 'all') query.append('category', params.category)
  if (params?.mediaType && params.mediaType !== 'all') query.append('media_type', params.mediaType)
  if (params?.species && params.species !== 'all') query.append('species', params.species)
  if (params?.location && params.location !== 'all') query.append('location', params.location)
  if (params?.dateFrom) query.append('date_from', params.dateFrom)
  if (params?.dateTo) query.append('date_to', params.dateTo)
  if (params?.photographer && params.photographer !== 'all') query.append('photographer', params.photographer)
  if (params?.programme && params.programme !== 'all') query.append('programme', params.programme)
  if (params?.reviewStatus && params.reviewStatus !== 'all') query.append('review_status', params.reviewStatus)
  if (params?.usageRights && params.usageRights !== 'all') query.append('usage_rights', params.usageRights)
  if (params?.sortBy) query.append('sort_by', params.sortBy)
  if (params?.page) query.append('page', params.page.toString())
  if (params?.pageSize) query.append('page_size', params.pageSize.toString())

  return `/api/media?${query.toString()}`
}
