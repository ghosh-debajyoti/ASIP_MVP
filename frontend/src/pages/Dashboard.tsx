import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Image,
  Sparkles,
  Layers,
  FolderSync,
  Clock,
  HardDrive,
  Cloud,
  CheckCircle2,
  XCircle,
  ArrowRight,
  Search,
  BookOpen,
  Camera,
  Briefcase,
  GraduationCap,
  Megaphone,
  User,
  Trees,
  FileText,
  Calendar,
  Palette,
  ExternalLink,
  ShieldCheck,
} from 'lucide-react'
import { dashboardService } from '../services/dashboard.service'
import { activityService } from '../services/activity.service'
import { driveService } from '../services/drive.service'
import { mediaService } from '../services/media.service'
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Skeleton } from '../components/ui/Skeleton'
import { AI_CATEGORIES, AICategory } from '../types/media'

export const Dashboard: React.FC = () => {
  const navigate = useNavigate()
  const [searchQuery, setSearchQuery] = useState('')

  // Dashboard Stats
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboardStats'],
    queryFn: () => dashboardService.getStats(),
  })

  // All media for exact category distribution
  const { data: mediaData, isLoading: mediaLoading } = useQuery({
    queryKey: ['mediaAllOverview'],
    queryFn: () => mediaService.getMedia({ pageSize: 100 }),
  })

  // Recent Activity
  const { data: activityData, isLoading: activityLoading } = useQuery({
    queryKey: ['recentActivity'],
    queryFn: () => activityService.getActivity({ pageSize: 5 }),
  })

  // Google Drive & Box Connections
  const { data: driveConn } = useQuery({
    queryKey: ['driveConnection'],
    queryFn: () => driveService.getConnection(),
  })

  const { data: boxConn } = useQuery({
    queryKey: ['boxConnection'],
    queryFn: () => driveService.getBoxConnection(),
  })

  // Calculate live numbers
  const allMedia = mediaData?.items || []
  const totalImages = stats?.total_images ?? (mediaData ? allMedia.filter(m => m.media_type === 'image').length : (stats?.photographs ?? 0))
  const aiClassified = stats?.ai_classified ?? allMedia.filter(m => (m.categories && m.categories.length > 0) || (m.verified_tags && m.verified_tags.length > 0)).length
  const unclassified = Math.max(0, totalImages - aiClassified)

  // Compute category count breakdown
  const categoryCounts: Record<string, number> = {}
  AI_CATEGORIES.forEach(cat => {
    categoryCounts[cat] = 0
  })
  allMedia.forEach(item => {
    item.categories?.forEach(cat => {
      if (categoryCounts[cat] !== undefined) {
        categoryCounts[cat] += 1
      }
    })
  })

  const categoriesDetected = Object.values(categoryCounts).filter(c => c > 0).length

  // Icon mapping for 10 initial categories
  const categoryMeta: Record<AICategory, { icon: React.ReactNode; color: string; border: string; bg: string }> = {
    'Research Friendly': {
      icon: <BookOpen className="w-4 h-4 text-blue-600" />,
      color: 'text-blue-700',
      border: 'border-blue-100 hover:border-blue-300',
      bg: 'bg-blue-50/60',
    },
    'Social Media Friendly': {
      icon: <Camera className="w-4 h-4 text-pink-600" />,
      color: 'text-pink-700',
      border: 'border-pink-100 hover:border-pink-300',
      bg: 'bg-pink-50/60',
    },
    'Professional': {
      icon: <Briefcase className="w-4 h-4 text-slate-700" />,
      color: 'text-slate-800',
      border: 'border-slate-200 hover:border-slate-300',
      bg: 'bg-slate-50',
    },
    'Educational': {
      icon: <GraduationCap className="w-4 h-4 text-emerald-600" />,
      color: 'text-emerald-700',
      border: 'border-emerald-100 hover:border-emerald-300',
      bg: 'bg-emerald-50/60',
    },
    'Marketing & Advertising': {
      icon: <Megaphone className="w-4 h-4 text-amber-600" />,
      color: 'text-amber-700',
      border: 'border-amber-100 hover:border-amber-300',
      bg: 'bg-amber-50/60',
    },
    'Personal': {
      icon: <User className="w-4 h-4 text-indigo-600" />,
      color: 'text-indigo-700',
      border: 'border-indigo-100 hover:border-indigo-300',
      bg: 'bg-indigo-50/60',
    },
    'Nature & Wildlife': {
      icon: <Trees className="w-4 h-4 text-teal-600" />,
      color: 'text-teal-700',
      border: 'border-teal-100 hover:border-teal-300',
      bg: 'bg-teal-50/60',
    },
    'Documents & Screenshots': {
      icon: <FileText className="w-4 h-4 text-cyan-600" />,
      color: 'text-cyan-700',
      border: 'border-cyan-100 hover:border-cyan-300',
      bg: 'bg-cyan-50/60',
    },
    'Events & Photography': {
      icon: <Calendar className="w-4 h-4 text-purple-600" />,
      color: 'text-purple-700',
      border: 'border-purple-100 hover:border-purple-300',
      bg: 'bg-purple-50/60',
    },
    'Creative & Design': {
      icon: <Palette className="w-4 h-4 text-violet-600" />,
      color: 'text-violet-700',
      border: 'border-violet-100 hover:border-violet-300',
      bg: 'bg-violet-50/60',
    },
  }

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (searchQuery.trim()) {
      navigate(`/media?search=${encodeURIComponent(searchQuery.trim())}`)
    } else {
      navigate('/media')
    }
  }

  return (
    <div className="space-y-8">
      {/* Top Banner & AI Search */}
      <div className="bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 rounded-2xl p-6 sm:p-8 text-white shadow-sm border border-slate-800">
        <div className="max-w-3xl space-y-3">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-indigo-200 text-xs font-semibold backdrop-blur-sm border border-white/10">
            <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
            <span>Centre for Wildlife Studies • Intelligent Cloud Layer</span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
            CWS SMART ARCHIVE
          </h1>

          <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
            AI-powered image classification and semantic visual discovery operating seamlessly over your connected Google Drive and Box accounts.
          </p>

          {/* Quick AI Search Bar */}
          <form onSubmit={handleSearchSubmit} className="pt-3">
            <div className="relative max-w-xl">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                placeholder="Search archive with AI natural language, visual concepts, or keywords..."
                className="w-full pl-10 pr-24 py-2.5 rounded-xl bg-white/10 border border-white/20 text-white placeholder-slate-400 text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400 focus:bg-white/15 transition-all shadow-inner"
              />
              <button
                type="submit"
                className="absolute right-1.5 top-1/2 -translate-y-1/2 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition-all shadow-sm"
              >
                Search
              </button>
            </div>
          </form>
        </div>
      </div>

      {/* 4 Compact Statistics Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Total Images */}
        <Card className="border border-slate-200 shadow-xs hover:border-slate-300 transition-all bg-white">
          <CardContent className="p-4 sm:p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">Total Images</span>
              <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center">
                <Image className="w-4 h-4" />
              </div>
            </div>
            <div className="mt-2">
              {statsLoading ? (
                <Skeleton className="h-7 w-16" />
              ) : (
                <div className="text-2xl font-bold text-slate-900 tracking-tight">{totalImages}</div>
              )}
              <p className="text-[11px] text-slate-400 mt-0.5">Indexed from connected drives</p>
            </div>
          </CardContent>
        </Card>

        {/* AI Classified Images */}
        <Card className="border border-slate-200 shadow-xs hover:border-slate-300 transition-all bg-white">
          <CardContent className="p-4 sm:p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">AI Classified</span>
              <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
                <Sparkles className="w-4 h-4" />
              </div>
            </div>
            <div className="mt-2">
              {statsLoading ? (
                <Skeleton className="h-7 w-16" />
              ) : (
                <div className="text-2xl font-bold text-slate-900 tracking-tight">{aiClassified}</div>
              )}
              <p className="text-[11px] text-slate-400 mt-0.5">Categorized by visual content</p>
            </div>
          </CardContent>
        </Card>

        {/* Unclassified Images */}
        <Card className="border border-slate-200 shadow-xs hover:border-slate-300 transition-all bg-white">
          <CardContent className="p-4 sm:p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">Unclassified</span>
              <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center">
                <Layers className="w-4 h-4" />
              </div>
            </div>
            <div className="mt-2">
              {statsLoading ? (
                <Skeleton className="h-7 w-16" />
              ) : (
                <div className="text-2xl font-bold text-slate-900 tracking-tight">{unclassified}</div>
              )}
              <p className="text-[11px] text-slate-400 mt-0.5">Awaiting automated classification</p>
            </div>
          </CardContent>
        </Card>

        {/* Total Categories */}
        <Card className="border border-slate-200 shadow-xs hover:border-slate-300 transition-all bg-white">
          <CardContent className="p-4 sm:p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">Categories Detected</span>
              <div className="w-8 h-8 rounded-lg bg-violet-50 text-violet-600 flex items-center justify-center">
                <Palette className="w-4 h-4" />
              </div>
            </div>
            <div className="mt-2">
              {statsLoading ? (
                <Skeleton className="h-7 w-16" />
              ) : (
                <div className="text-2xl font-bold text-slate-900 tracking-tight">
                  {categoriesDetected} <span className="text-xs font-normal text-slate-400">/ 10</span>
                </div>
              )}
              <p className="text-[11px] text-slate-400 mt-0.5">Active AI taxonomies</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Connected Storage Status Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Google Drive Status */}
        <div className="p-4 rounded-xl border border-slate-200 bg-white flex items-center justify-between shadow-xs">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600">
              <HardDrive className="w-4 h-4" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold text-slate-900">Google Drive</span>
                {driveConn?.connected ? (
                  <span className="inline-flex items-center gap-1 text-[10px] text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded-md font-medium border border-emerald-200">
                    <CheckCircle2 className="w-2.5 h-2.5" /> Connected
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-[10px] text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded-md font-medium border border-slate-200">
                    <XCircle className="w-2.5 h-2.5" /> Disconnected
                  </span>
                )}
              </div>
              <p className="text-[11px] text-slate-400 mt-0.5">
                {driveConn?.connected ? driveConn.google_email || 'Account active' : 'Connect in Settings or Profile'}
              </p>
            </div>
          </div>
          <Link
            to="/settings"
            className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 px-2.5 py-1 rounded-lg hover:bg-indigo-50 transition-colors"
          >
            {driveConn?.connected ? 'Manage' : 'Connect'}
          </Link>
        </div>

        {/* Box Status */}
        <div className="p-4 rounded-xl border border-slate-200 bg-white flex items-center justify-between shadow-xs">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-sky-50 border border-sky-100 flex items-center justify-center text-sky-600">
              <Cloud className="w-4 h-4" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold text-slate-900">Box Cloud Storage</span>
                {boxConn?.connected ? (
                  <span className="inline-flex items-center gap-1 text-[10px] text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded-md font-medium border border-emerald-200">
                    <CheckCircle2 className="w-2.5 h-2.5" /> Connected
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-[10px] text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded-md font-medium border border-slate-200">
                    <XCircle className="w-2.5 h-2.5" /> Disconnected
                  </span>
                )}
              </div>
              <p className="text-[11px] text-slate-400 mt-0.5">
                {boxConn?.connected ? boxConn.box_email || 'Account active' : 'Connect in Settings or Profile'}
              </p>
            </div>
          </div>
          <Link
            to="/settings"
            className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 px-2.5 py-1 rounded-lg hover:bg-indigo-50 transition-colors"
          >
            {boxConn?.connected ? 'Manage' : 'Connect'}
          </Link>
        </div>
      </div>

      {/* AI Classification Overview (10 Initial Categories) */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900 tracking-tight flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-indigo-600" />
              <span>AI Classification Overview</span>
            </h2>
            <p className="text-xs text-slate-500">
              Visual content taxonomy automatically assigned to images from connected storage.
            </p>
          </div>
          <Link
            to="/media"
            className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 flex items-center gap-1"
          >
            <span>View All in Media</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
          {AI_CATEGORIES.map(category => {
            const meta = categoryMeta[category]
            const count = categoryCounts[category] || 0
            return (
              <button
                key={category}
                onClick={() => navigate(`/media?category=${encodeURIComponent(category)}`)}
                className={`p-3.5 rounded-xl border ${meta.border} bg-white hover:shadow-xs transition-all text-left group flex flex-col justify-between h-24`}
              >
                <div className="flex items-center justify-between w-full">
                  <div className={`w-7 h-7 rounded-lg ${meta.bg} flex items-center justify-center shrink-0`}>
                    {meta.icon}
                  </div>
                  <span className="text-xs font-bold text-slate-800 tabular-nums">
                    {count}
                  </span>
                </div>
                <div>
                  <div className={`text-xs font-semibold ${meta.color} group-hover:text-indigo-600 transition-colors leading-tight line-clamp-1`}>
                    {category}
                  </div>
                  <span className="text-[10px] text-slate-400">
                    {count === 1 ? '1 image' : `${count} images`}
                  </span>
                </div>
              </button>
            )
          })}
        </div>
      </div>

      {/* Recent Activity & Recent Images Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Activity */}
        <Card className="border border-slate-200 shadow-xs bg-white">
          <CardHeader className="p-5 pb-3 flex flex-row items-center justify-between">
            <CardTitle className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Clock className="w-4 h-4 text-indigo-600" />
              <span>Recent Activity</span>
            </CardTitle>
            <Link
              to="/activity"
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-700"
            >
              View Full Log
            </Link>
          </CardHeader>

          <CardContent className="p-5 pt-0">
            {activityLoading ? (
              <div className="space-y-3 py-2">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
            ) : !activityData?.items || activityData.items.length === 0 ? (
              /* Genuine Empty State */
              <div className="text-center py-8 px-4 rounded-xl border border-dashed border-slate-200 bg-slate-50/50">
                <Clock className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                <h4 className="text-xs font-bold text-slate-700">No Recent Activity</h4>
                <p className="text-[11px] text-slate-400 max-w-xs mx-auto mt-1">
                  Actions such as cloud storage synchronizations, AI classifications, and manual category revisions will appear here chronologically.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {activityData.items.map(item => (
                  <div key={item.id} className="py-2.5 flex items-start gap-3 first:pt-1 last:pb-1">
                    <span className="w-2 h-2 rounded-full bg-indigo-500 mt-1.5 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium text-slate-800 leading-tight truncate">
                        {item.action_label}
                      </p>
                      <p className="text-[11px] text-slate-400 mt-0.5 truncate">
                        {item.entity_title} • by {item.user_name}
                      </p>
                    </div>
                    <span className="text-[10px] text-slate-400 shrink-0">
                      {new Date(item.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recently Added Images */}
        <Card className="border border-slate-200 shadow-xs bg-white">
          <CardHeader className="p-5 pb-3 flex flex-row items-center justify-between">
            <CardTitle className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Image className="w-4 h-4 text-indigo-600" />
              <span>Recently Added Images</span>
            </CardTitle>
            <Link
              to="/media"
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-700"
            >
              Browse Media
            </Link>
          </CardHeader>

          <CardContent className="p-5 pt-0">
            {mediaLoading ? (
              <div className="grid grid-cols-2 gap-3 py-2">
                <Skeleton className="h-28 rounded-xl" />
                <Skeleton className="h-28 rounded-xl" />
              </div>
            ) : allMedia.length === 0 ? (
              /* Genuine Empty State */
              <div className="text-center py-8 px-4 rounded-xl border border-dashed border-slate-200 bg-slate-50/50">
                <Image className="w-8 h-8 text-slate-300 mx-auto mb-2" />
                <h4 className="text-xs font-bold text-slate-700">No Images in Archive</h4>
                <p className="text-[11px] text-slate-400 max-w-xs mx-auto mt-1 mb-3">
                  Connect your Google Drive or Box storage to automatically index and classify images.
                </p>
                <div className="flex justify-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => navigate('/settings')}
                    className="text-xs"
                  >
                    Manage Storage Connections
                  </Button>
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-3">
                {allMedia.slice(0, 4).map(item => (
                  <div
                    key={item.id}
                    onClick={() => navigate(`/media/${item.id}`)}
                    className="cursor-pointer group relative rounded-xl overflow-hidden border border-slate-200 bg-slate-100 hover:shadow-xs transition-all"
                  >
                    <div className="aspect-4/3 w-full overflow-hidden bg-slate-200 flex items-center justify-center">
                      {item.thumbnail_url || item.drive_thumbnail_link ? (
                        <img
                          src={item.thumbnail_url || item.drive_thumbnail_link}
                          alt={item.file_name}
                          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                        />
                      ) : (
                        <Image className="w-6 h-6 text-slate-400" />
                      )}
                    </div>
                    <div className="p-2 bg-white">
                      <p className="text-xs font-semibold text-slate-800 truncate">{item.file_name}</p>
                      <div className="flex items-center gap-1 mt-1">
                        {item.categories && item.categories[0] ? (
                          <span className="text-[9px] font-medium px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 truncate">
                            {item.categories[0]}
                          </span>
                        ) : (
                          <span className="text-[9px] text-slate-400">Unclassified</span>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
