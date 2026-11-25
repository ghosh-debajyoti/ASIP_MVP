import React, { useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Image as ImageIcon,
  Sparkles,
  Clock,
  CheckCircle2,
  ArrowRight,
  Lock,
  Activity,
  BarChart3,
  Cpu,
} from 'lucide-react'
import { dashboardService } from '../services/dashboard.service'
import { mediaService } from '../services/media.service'
import { activityService } from '../services/activity.service'
import { useAuth } from '../context/AuthContext'
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Alert } from '../components/ui/Alert'
import { Skeleton } from '../components/ui/Skeleton'
import { AI_CATEGORIES, AICategory } from '../types/media'

export const Dashboard: React.FC = () => {
  const { isAuthenticated, isAuthLoading } = useAuth()

  const {
    data: stats,
    isLoading: statsLoading,
    isError: statsError,
    error: statsErrObj,
    refetch: refetchStats,
  } = useQuery({
    queryKey: ['dashboardStats'],
    queryFn: () => dashboardService.getStats(),
    enabled: isAuthenticated,
  })

  const {
    data: recentMedia,
    isLoading: recentLoading,
    isError: recentError,
    refetch: refetchRecent,
  } = useQuery({
    queryKey: ['recentMedia'],
    queryFn: () => dashboardService.getRecentMedia(4),
    enabled: isAuthenticated,
  })

  const { data: mediaSample, isLoading: sampleLoading } = useQuery({
    queryKey: ['dashboardMediaSample'],
    queryFn: () => mediaService.getMedia({ page: 1, pageSize: 100 }),
    enabled: isAuthenticated,
  })

  const { data: recentActivity, isLoading: activityLoading } = useQuery({
    queryKey: ['dashboardRecentActivity'],
    queryFn: () => activityService.getActivity({ pageSize: 5 }),
    enabled: isAuthenticated,
  })

  const derivedMetrics = useMemo(() => {
    const items = mediaSample?.items || []
    let aiClassified = 0
    let completed = 0
    let uncertain = 0
    let failed = 0
    let notAnalyzed = 0
    const categoryCounts: Record<string, number> = {}

    for (const item of items) {
      if (item.ai_analysis_status === 'completed') {
        completed += 1
        aiClassified += 1
      } else if (item.ai_analysis_status === 'uncertain') {
        uncertain += 1
        aiClassified += 1
      } else if (item.ai_analysis_status === 'failed') {
        failed += 1
      } else {
        notAnalyzed += 1
      }

      for (const cat of item.ai_categories || []) {
        categoryCounts[cat.name] = (categoryCounts[cat.name] || 0) + 1
      }
    }

    const sortedCategories = Object.entries(categoryCounts)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 6)

    return {
      aiClassified,
      completed,
      uncertain,
      failed,
      notAnalyzed,
      sortedCategories,
      sampleTotal: items.length,
    }
  }, [mediaSample])

  if (isAuthLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-9 w-64" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map(n => (
            <Skeleton key={n} className="h-28 rounded-2xl" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Skeleton className="h-72 rounded-2xl" />
          <Skeleton className="h-72 rounded-2xl" />
        </div>
      </div>
    )
  }

  if (!isAuthenticated) {
    return (
      <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center max-w-lg mx-auto my-12 space-y-4 shadow-subtle">
        <div className="w-12 h-12 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto text-slate-600">
          <Lock className="w-5 h-5" />
        </div>
        <div className="space-y-1">
          <h2 className="text-lg font-semibold text-slate-900">Sign in to view Archive Overview</h2>
          <p className="text-sm text-slate-500">
            Dashboard metrics reflect live records from your authenticated workspace.
          </p>
        </div>
        <Link
          to="/profile"
          className="inline-flex items-center justify-center px-4 py-2 rounded-xl bg-slate-900 text-white text-sm font-medium hover:bg-slate-800 transition-colors"
        >
          Go to Profile & Sign In
        </Link>
      </div>
    )
  }

  const statCards = [
    {
      label: 'Total Indexed Media',
      value: stats?.total_media ?? 0,
      subtext: `${stats?.photographs ?? 0} images • ${stats?.videos ?? 0} videos`,
      icon: ImageIcon,
    },
    {
      label: 'AI-Classified Images',
      value: derivedMetrics.aiClassified,
      subtext:
        derivedMetrics.sampleTotal > 0
          ? `Out of ${derivedMetrics.sampleTotal} loaded assets`
          : 'No analyzed records yet',
      icon: Sparkles,
    },
    {
      label: 'Pending AI Review',
      value: stats?.pending_reviews ?? 0,
      subtext: 'Items awaiting tag verification',
      icon: Clock,
    },
    {
      label: 'Verified Media',
      value: Math.max(0, (stats?.total_media ?? 0) - (stats?.pending_reviews ?? 0)),
      subtext: 'All suggested tags resolved',
      icon: CheckCircle2,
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
      {/* Clean Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Dashboard</h1>
          <p className="text-sm text-slate-500 mt-1">
            Live overview of indexed media assets, AI classification coverage, and processing activity.
          </p>
        </div>

        <Link
          to="/media"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold hover:bg-slate-800 transition-colors self-start sm:self-auto"
        >
          <span>Browse Media Library</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      {/* Error State */}
      {(statsError || recentError) && (
        <Alert variant="error" title="Unable to load dashboard metrics">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <span>
              {(statsErrObj as Error)?.message || 'Failed to retrieve live statistics from the backend API.'}
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                refetchStats()
                refetchRecent()
              }}
            >
              Retry
            </Button>
          </div>
        </Alert>
      )}

      {/* Primary KPI Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map(card => {
          const Icon = card.icon
          return (
            <Card key={card.label} className="p-5">
              <div className="flex items-start justify-between">
                <span className="text-xs font-medium text-slate-500">{card.label}</span>
                <div className="p-2 rounded-xl bg-slate-100 text-slate-700">
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div className="mt-3">
                {statsLoading || sampleLoading ? (
                  <Skeleton className="h-8 w-16 mb-1.5" />
                ) : (
                  <div className="text-2xl font-bold text-slate-900 tracking-tight">
                    {card.value}
                  </div>
                )}
                <p className="text-xs text-slate-400 mt-1">{card.subtext}</p>
              </div>
            </Card>
          )
        })}
      </div>

      {/* Middle Row: Category Distribution & AI Processing Status */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-slate-500" />
              <CardTitle>Category Distribution</CardTitle>
            </div>
            <span className="text-xs text-slate-400">From AI classifications</span>
          </CardHeader>
          <CardContent>
            {sampleLoading ? (
              <div className="space-y-3">
                {[1, 2, 3].map(i => (
                  <Skeleton key={i} className="h-6 rounded-lg" />
                ))}
              </div>
            ) : derivedMetrics.sortedCategories.length === 0 ? (
              <div className="py-10 text-center text-xs text-slate-400">
                No AI classification categories recorded yet.
              </div>
            ) : (
              <div className="space-y-3">
                {derivedMetrics.sortedCategories.map(([name, count]) => {
                  const pct = Math.round((count / Math.max(1, derivedMetrics.sampleTotal)) * 100)
                  return (
                    <div key={name} className="space-y-1">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-medium text-slate-800">{name}</span>
                        <span className="text-slate-500">
                          {count} asset{count === 1 ? '' : 's'} ({pct}%)
                        </span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                        <div
                          className="h-full bg-cws-navy rounded-full transition-all"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Cpu className="w-4 h-4 text-slate-500" />
              <CardTitle>AI Processing Status</CardTitle>
            </div>
            <span className="text-xs text-slate-400">Indexed media states</span>
          </CardHeader>
          <CardContent>
            {sampleLoading ? (
              <div className="space-y-3">
                {[1, 2, 3, 4].map(i => (
                  <Skeleton key={i} className="h-8 rounded-lg" />
                ))}
              </div>
            ) : derivedMetrics.sampleTotal === 0 ? (
              <div className="py-10 text-center text-xs text-slate-400">
                No indexed media available for AI processing summary.
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-3">
                <div className="p-3.5 rounded-xl bg-emerald-50/70 border border-emerald-200/80">
                  <div className="text-xs text-emerald-700 font-medium">Completed</div>
                  <div className="text-xl font-bold text-emerald-900 mt-1">
                    {derivedMetrics.completed}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-amber-50/70 border border-amber-200/80">
                  <div className="text-xs text-amber-700 font-medium">Uncertain</div>
                  <div className="text-xl font-bold text-amber-900 mt-1">
                    {derivedMetrics.uncertain}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                  <div className="text-xs text-slate-600 font-medium">Not Analyzed</div>
                  <div className="text-xl font-bold text-slate-900 mt-1">
                    {derivedMetrics.notAnalyzed}
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-rose-50/70 border border-rose-200/80">
                  <div className="text-xs text-rose-700 font-medium">Failed</div>
                  <div className="text-xl font-bold text-rose-900 mt-1">
                    {derivedMetrics.failed}
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Bottom Row: Recent Media Additions & Recent Processing Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <Card>
            <CardHeader className="flex items-center justify-between">
              <CardTitle>Recent Media Additions</CardTitle>
              <Link to="/media" className="text-xs font-semibold text-cws-navy hover:underline">
                View all
              </Link>
            </CardHeader>
            <CardContent>
              {recentLoading ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {[1, 2].map(n => (
                    <Skeleton key={n} className="h-44 rounded-xl" />
                  ))}
                </div>
              ) : !recentMedia || recentMedia.length === 0 ? (
                <div className="py-10 text-center text-xs text-slate-400">
                  No media has been indexed yet.
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {recentMedia.map(item => (
                    <Link
                      key={item.id}
                      to={`/media/${item.id}`}
                      className="group rounded-xl border border-slate-200 overflow-hidden hover:border-slate-300 hover:shadow-card transition-all bg-white"
                    >
                      <div className="aspect-16/10 bg-slate-100 overflow-hidden">
                        <img
                          src={item.thumbnail_url}
                          alt={item.file_name}
                          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                        />
                      </div>
                      <div className="p-3 flex items-center justify-between gap-2">
                        <div className="min-w-0">
                          <div className="text-xs font-semibold text-slate-900 truncate">
                            {item.species_common || item.file_name}
                          </div>
                          <div className="text-[11px] text-slate-400 truncate">
                            {item.capture_date || 'Date not recorded'}
                          </div>
                        </div>
                        <Badge
                          variant={item.review_status === 'verified' ? 'success' : 'warning'}
                          size="sm"
                        >
                          {item.review_status}
                        </Badge>
                      </div>
                    </Link>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-slate-500" />
              <CardTitle>Recent Activity</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            {activityLoading ? (
              <div className="space-y-3">
                {[1, 2, 3].map(n => (
                  <Skeleton key={n} className="h-10 rounded-lg" />
                ))}
              </div>
            ) : !recentActivity || recentActivity.items.length === 0 ? (
              <div className="py-10 text-center text-xs text-slate-400">
                No recent processing activity recorded.
              </div>
            ) : (
              <div className="space-y-3">
                {recentActivity.items.map(act => (
                  <div
                    key={act.id}
                    className="pb-3 border-b last:border-b-0 border-slate-100 last:pb-0 space-y-0.5"
                  >
                    <div className="text-xs font-semibold text-slate-900 truncate">
                      {act.action_label}
                    </div>
                    <div className="text-[11px] text-slate-500 truncate">
                      {act.entity_title} • {act.user_name}
                    </div>
                    <div className="text-[10px] text-slate-400">
                      {act.timestamp ? act.timestamp.replace('T', ' ').slice(0, 16) : ''}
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
