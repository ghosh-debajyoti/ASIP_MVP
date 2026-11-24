import React from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Image,
  Video,
  CheckSquare,
  BookOpen,
  Clock,
  ArrowRight,
  Search,
  RefreshCw,
  FolderSync,
  Compass,
  FileCheck,
} from 'lucide-react'
import { dashboardService } from '../services/dashboard.service'
import { Card, CardHeader, CardTitle, CardContent } from '../components/ui/Card'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { FactStatusBadge } from '../components/facts/FactStatusBadge'
import { Skeleton } from '../components/ui/Skeleton'

export const Dashboard: React.FC = () => {
  const navigate = useNavigate()

  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboardStats'],
    queryFn: () => dashboardService.getStats(),
  })

  const { data: recentMedia, isLoading: mediaLoading } = useQuery({
    queryKey: ['recentMedia'],
    queryFn: () => dashboardService.getRecentMedia(4),
  })

  const { data: recentFacts, isLoading: factsLoading } = useQuery({
    queryKey: ['recentFacts'],
    queryFn: () => dashboardService.getRecentFacts(3),
  })

  const statCards = [
    {
      label: 'Indexed Media',
      value: stats?.total_media,
      subtext: `${stats?.photographs ?? 0} photos • ${stats?.videos ?? 0} videos`,
      icon: <Image className="w-5 h-5 text-cws-navy" />,
      color: 'bg-cws-navy-50 text-cws-navy border-cws-navy-200',
      link: '/media',
    },
    {
      label: 'Pending Reviews',
      value: stats?.pending_reviews,
      subtext: 'AI label suggestions awaiting review',
      icon: <Clock className="w-5 h-5 text-amber-600" />,
      color: 'bg-amber-50 text-amber-900 border-amber-200',
      link: '/ai-review',
    },
    {
      label: 'Approved Facts',
      value: stats?.approved_facts,
      subtext: 'Verified institutional statistics',
      icon: <FileCheck className="w-5 h-5 text-emerald-600" />,
      color: 'bg-emerald-50 text-emerald-900 border-emerald-200',
      link: '/facts?approvalStatus=approved',
    },
    {
      label: 'Facts Awaiting Approval',
      value: stats?.facts_awaiting_approval,
      subtext: `${stats?.outdated_facts ?? 0} outdated items flagged`,
      icon: <BookOpen className="w-5 h-5 text-cws-green" />,
      color: 'bg-cws-green-50 text-cws-green border-cws-green-200',
      link: '/facts?approvalStatus=pending',
    },
  ]

  return (
    <div className="space-y-8">
      {/* Welcome Section */}
      <div className="bg-gradient-to-r from-cws-navy to-cws-navy-900 rounded-2xl p-6 sm:p-8 text-white shadow-elevated relative overflow-hidden">
        <div className="relative z-10 max-w-2xl space-y-3">
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-white/10 text-cws-yellow text-xs font-semibold backdrop-blur-sm border border-white/10">
            <Compass className="w-3.5 h-3.5" />
            <span>Centre for Wildlife Studies Media Layer</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
            Welcome to CWS SMART ARCHIVE
          </h1>
          <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
            Intelligent discovery over CWS's Google Drive archive. Search wildlife photographs,
            verify AI metadata, and access verified institutional statistics.
          </p>

          {/* Quick Action Buttons */}
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Button
              variant="accent"
              onClick={() => navigate('/media')}
              leftIcon={<Image className="w-4 h-4" />}
            >
              Search Media Library
            </Button>
            <Button
              variant="outline"
              className="bg-white/10 text-white border-white/20 hover:bg-white/20"
              onClick={() => navigate('/facts')}
              leftIcon={<BookOpen className="w-4 h-4" />}
            >
              Browse Approved Facts
            </Button>
            <Button
              variant="outline"
              className="bg-white/10 text-white border-white/20 hover:bg-white/20"
              onClick={() => navigate('/ai-review')}
              leftIcon={<CheckSquare className="w-4 h-4" />}
            >
              Review AI Tags
            </Button>
          </div>
        </div>

        {/* Decorative backdrop graphics */}
        <div className="absolute right-0 bottom-0 opacity-10 translate-x-8 translate-y-8 pointer-events-none hidden md:block">
          <svg width="340" height="340" viewBox="0 0 24 24" fill="currentColor">
            <path d="M4 18L12 6L20 18H4Z" />
          </svg>
        </div>
      </div>

      {/* Live Statistics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card, i) => (
          <Link key={i} to={card.link} className="block group">
            <Card hoverable className="p-5 h-full flex flex-col justify-between">
              <div className="flex items-start justify-between">
                <span className="text-xs font-semibold text-cws-text-secondary uppercase tracking-wider">
                  {card.label}
                </span>
                <div className={`p-2 rounded-lg border ${card.color}`}>{card.icon}</div>
              </div>

              <div className="mt-4">
                {statsLoading ? (
                  <Skeleton className="h-8 w-16 mb-2" />
                ) : (
                  <div className="text-3xl font-extrabold text-cws-navy tracking-tight">
                    {card.value ?? 0}
                  </div>
                )}
                <div className="text-xs text-cws-text-muted mt-1 font-medium">
                  {card.subtext}
                </div>
              </div>
            </Card>
          </Link>
        ))}
      </div>

      {/* Main Grid: Recently Indexed Media & Recently Updated Facts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column (2 cols): Recently Indexed Media */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-cws-navy">Recently Indexed Media</h2>
              <p className="text-xs text-cws-text-secondary">
                Latest photographs and video captures linked to Google Drive
              </p>
            </div>
            <Link
              to="/media"
              className="text-xs font-semibold text-cws-green hover:underline flex items-center gap-1"
            >
              <span>Explore all media</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          {mediaLoading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {[1, 2, 3, 4].map(n => (
                <Skeleton key={n} className="h-64 rounded-xl" />
              ))}
            </div>
          ) : recentMedia && recentMedia.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {recentMedia.map(item => (
                <div
                  key={item.id}
                  className="bg-white rounded-xl border border-cws-border overflow-hidden hover:shadow-card hover:border-cws-navy-300 transition-all flex flex-col group"
                >
                  <div className="relative aspect-16/10 bg-slate-100 overflow-hidden">
                    <img
                      src={item.thumbnail_url}
                      alt={item.file_name}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                    <div className="absolute top-2 left-2 px-2 py-0.5 rounded bg-cws-navy-950/75 text-white text-[10px] font-medium flex items-center gap-1">
                      {item.media_type === 'video' ? (
                        <>
                          <Video className="w-3 h-3 text-cws-yellow" /> Video
                        </>
                      ) : (
                        <>
                          <Image className="w-3 h-3 text-emerald-300" /> Photo
                        </>
                      )}
                    </div>
                  </div>
                  <div className="p-4 flex-1 flex flex-col justify-between space-y-2">
                    <div>
                      <h4 className="text-sm font-semibold text-cws-navy line-clamp-1 group-hover:text-cws-green transition-colors">
                        <Link to={`/media/${item.id}`}>{item.species_common || item.file_name}</Link>
                      </h4>
                      <p className="text-xs text-cws-text-secondary line-clamp-1 mt-0.5">
                        {item.location || 'Location not specified'}
                      </p>
                    </div>
                    <div className="flex items-center justify-between pt-2 border-t border-cws-borderSubtle text-xs text-cws-text-muted">
                      <span>{item.capture_date || 'Date not recorded'}</span>
                      <Link
                        to={`/media/${item.id}`}
                        className="font-semibold text-cws-navy hover:text-cws-green"
                      >
                        Inspect
                      </Link>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-8 text-center bg-white rounded-xl border border-cws-border text-sm text-slate-400">
              No media indexed yet. Trigger a Google Drive sync.
            </div>
          )}
        </div>

        {/* Right Column (1 col): Recently Updated Approved Facts & Queue */}
        <div className="space-y-6">
          {/* Recent Facts */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-cws-navy">Approved Facts</h2>
                <p className="text-xs text-cws-text-secondary">Source-linked statistics</p>
              </div>
              <Link
                to="/facts"
                className="text-xs font-semibold text-cws-green hover:underline flex items-center gap-1"
              >
                <span>All facts</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            {factsLoading ? (
              <div className="space-y-3">
                {[1, 2, 3].map(n => (
                  <Skeleton key={n} className="h-24 rounded-xl" />
                ))}
              </div>
            ) : recentFacts && recentFacts.length > 0 ? (
              <div className="space-y-3">
                {recentFacts.map(fact => (
                  <div
                    key={fact.id}
                    className="p-4 rounded-xl bg-white border border-cws-border hover:shadow-subtle hover:border-cws-navy-300 transition-all space-y-2 group"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <Badge variant="info" size="sm">
                        {fact.category}
                      </Badge>
                      <FactStatusBadge status={fact.approval_status} size="sm" />
                    </div>
                    <h4 className="text-xs font-bold text-cws-navy group-hover:text-cws-green transition-colors leading-snug">
                      <Link to={`/facts/${fact.id}`}>{fact.title}</Link>
                    </h4>
                    <p className="text-xs text-cws-text-secondary line-clamp-2 leading-relaxed">
                      {fact.fact_value}
                    </p>
                    <div className="text-[11px] text-cws-text-muted pt-1 border-t border-cws-borderSubtle flex items-center justify-between">
                      <span className="truncate max-w-[180px]">{fact.reporting_period}</span>
                      <Link
                        to={`/facts/${fact.id}`}
                        className="font-medium text-cws-navy hover:underline"
                      >
                        Verify
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-6 text-center bg-white rounded-xl border border-cws-border text-sm text-slate-400">
                No institutional facts recorded.
              </div>
            )}
          </div>

          {/* Pending Queue Highlight */}
          <div className="p-5 rounded-xl bg-cws-green-50 border border-cws-green-200 space-y-3">
            <div className="flex items-center gap-2 text-cws-green-900 font-bold text-sm">
              <CheckSquare className="w-4 h-4 text-cws-green" />
              <span>Pending Reviews Queue</span>
            </div>
            <p className="text-xs text-cws-green-800 leading-relaxed">
              You have <strong>{stats?.pending_reviews ?? 0} media records</strong> with unverified
              AI label detections awaiting reviewer confirmation.
            </p>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/ai-review')}
              className="w-full"
            >
              Open AI Tag Review Queue
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}
