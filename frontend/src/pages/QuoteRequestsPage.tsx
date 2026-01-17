import { useEffect, useState } from 'react';
import {
  Ship,
  Plane,
  HelpCircle,
  Trash2,
  AlertTriangle,
  Clock,
  CheckCircle2,
  Loader2,
  XCircle,
  MessageSquare,
  ArrowRight,
} from 'lucide-react';
import {
  getQuoteRequests,
  getQuoteRequest,
  deleteQuoteRequest,
  type QuoteRequestListItem,
  type QuoteRequest,
  type AgentStatus,
} from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';

function getModeIcon(mode: string) {
  switch (mode) {
    case 'sea':
      return <Ship className="h-4 w-4" />;
    case 'air':
      return <Plane className="h-4 w-4" />;
    default:
      return <HelpCircle className="h-4 w-4" />;
  }
}

function getAgentStatusIcon(status: AgentStatus) {
  switch (status) {
    case 'pending':
      return <Clock className="h-4 w-4" />;
    case 'processing':
      return <Loader2 className="h-4 w-4 animate-spin" />;
    case 'awaiting_clarification':
      return <MessageSquare className="h-4 w-4" />;
    case 'quoted':
      return <CheckCircle2 className="h-4 w-4" />;
    case 'error':
      return <XCircle className="h-4 w-4" />;
  }
}

function getAgentStatusBadge(status: AgentStatus) {
  const variants: Record<AgentStatus, { variant: 'default' | 'secondary' | 'destructive' | 'outline' | 'success' | 'warning'; label: string }> = {
    pending: { variant: 'secondary', label: 'Pending' },
    processing: { variant: 'default', label: 'Processing' },
    awaiting_clarification: { variant: 'warning', label: 'Needs Review' },
    quoted: { variant: 'success', label: 'Quoted' },
    error: { variant: 'destructive', label: 'Error' },
  };
  const { variant, label } = variants[status];
  return (
    <Badge variant={variant} className="gap-1">
      {getAgentStatusIcon(status)}
      {label}
    </Badge>
  );
}

function formatDate(dateString: string) {
  return new Date(dateString).toLocaleString();
}

function formatRelativeTime(dateString: string) {
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  return `${diffDays}d ago`;
}

type FilterType = 'all' | 'needs_review' | 'processing' | 'quoted' | 'error';

export function QuoteRequestsPage() {
  const [requests, setRequests] = useState<QuoteRequestListItem[]>([]);
  const [selectedRequest, setSelectedRequest] = useState<QuoteRequest | null>(null);
  const [loading, setLoading] = useState(true);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [filter, setFilter] = useState<FilterType>('all');

  const fetchRequests = async () => {
    setLoading(true);
    try {
      let params: Parameters<typeof getQuoteRequests>[0] = {};
      switch (filter) {
        case 'needs_review':
          params = { requires_human_review: true };
          break;
        case 'processing':
          params = { agent_status: 'processing' };
          break;
        case 'quoted':
          params = { agent_status: 'quoted' };
          break;
        case 'error':
          params = { agent_status: 'error' };
          break;
      }
      const data = await getQuoteRequests(params);
      setRequests(data);
    } catch (error) {
      console.error('Failed to fetch quote requests:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRequests();
  }, [filter]);

  const handleRowClick = async (id: number) => {
    setDrawerOpen(true);
    setDetailLoading(true);
    try {
      const data = await getQuoteRequest(id);
      setSelectedRequest(data);
    } catch (error) {
      console.error('Failed to fetch quote request:', error);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleDelete = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    if (!confirm('Are you sure you want to delete this quote request?')) return;
    try {
      await deleteQuoteRequest(id);
      setRequests(requests.filter((r) => r.id !== id));
      if (selectedRequest?.id === id) {
        setDrawerOpen(false);
        setSelectedRequest(null);
      }
    } catch (error) {
      console.error('Failed to delete quote request:', error);
    }
  };

  const needsReviewCount = requests.filter((r) => r.requires_human_review).length;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Quote Requests</h1>
          <p className="text-muted-foreground">
            Monitor and manage incoming freight quote requests
          </p>
        </div>
        {needsReviewCount > 0 && filter !== 'needs_review' && (
          <Button
            variant="outline"
            className="gap-2 border-yellow-500 text-yellow-600"
            onClick={() => setFilter('needs_review')}
          >
            <AlertTriangle className="h-4 w-4" />
            {needsReviewCount} need{needsReviewCount === 1 ? 's' : ''} review
          </Button>
        )}
      </div>

      <Tabs value={filter} onValueChange={(v) => setFilter(v as FilterType)}>
        <TabsList>
          <TabsTrigger value="all">All</TabsTrigger>
          <TabsTrigger value="needs_review" className="gap-1">
            <AlertTriangle className="h-3 w-3" />
            Needs Review
          </TabsTrigger>
          <TabsTrigger value="processing">Processing</TabsTrigger>
          <TabsTrigger value="quoted">Quoted</TabsTrigger>
          <TabsTrigger value="error">Errors</TabsTrigger>
        </TabsList>
      </Tabs>

      <div className="rounded-md border">
        {loading ? (
          <div className="flex items-center justify-center p-8">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        ) : requests.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground">
            No quote requests found
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-[100px]">ID</TableHead>
                <TableHead>Sender</TableHead>
                <TableHead className="max-w-[300px]">Subject</TableHead>
                <TableHead>Routes</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Received</TableHead>
                <TableHead className="w-[50px]"></TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {requests.map((request) => (
                <TableRow
                  key={request.id}
                  className="cursor-pointer"
                  onClick={() => handleRowClick(request.id)}
                >
                  <TableCell className="font-mono text-sm">
                    #{request.id}
                  </TableCell>
                  <TableCell>
                    <div>
                      <p className="font-medium">
                        {request.sender_name || request.sender_email.split('@')[0]}
                      </p>
                      <p className="text-sm text-muted-foreground">
                        {request.sender_email}
                      </p>
                    </div>
                  </TableCell>
                  <TableCell className="max-w-[300px]">
                    <p className="truncate">{request.subject}</p>
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline">{request.route_count} route{request.route_count !== 1 ? 's' : ''}</Badge>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      {getAgentStatusBadge(request.agent_status)}
                      {request.requires_human_review && (
                        <AlertTriangle className="h-4 w-4 text-yellow-500" />
                      )}
                    </div>
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {formatRelativeTime(request.received_at)}
                  </TableCell>
                  <TableCell>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={(e) => handleDelete(e, request.id)}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </div>

      <Sheet open={drawerOpen} onOpenChange={setDrawerOpen}>
        <SheetContent className="w-full sm:max-w-xl overflow-hidden flex flex-col">
          {detailLoading ? (
            <div className="flex items-center justify-center h-full">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : selectedRequest ? (
            <>
              <SheetHeader>
                <div className="flex items-center gap-2">
                  <SheetTitle>Request #{selectedRequest.id}</SheetTitle>
                  {getAgentStatusBadge(selectedRequest.agent_status)}
                </div>
                <SheetDescription>{selectedRequest.subject}</SheetDescription>
              </SheetHeader>

              <ScrollArea className="flex-1 -mx-6 px-6">
                <div className="space-y-6 pb-6">
                  {/* Clarification Banner */}
                  {selectedRequest.requires_human_review && (
                    <div className="rounded-lg border border-yellow-500 bg-yellow-50 p-4">
                      <div className="flex items-start gap-3">
                        <AlertTriangle className="h-5 w-5 text-yellow-600 mt-0.5" />
                        <div>
                          <p className="font-medium text-yellow-800">
                            Human Review Required
                          </p>
                          {selectedRequest.clarification_reason && (
                            <p className="text-sm text-yellow-700 mt-1">
                              {selectedRequest.clarification_reason}
                            </p>
                          )}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Email Details */}
                  <div className="space-y-4">
                    <h3 className="font-semibold">Email Details</h3>
                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <p className="text-muted-foreground">From</p>
                        <p className="font-medium">
                          {selectedRequest.sender_name && (
                            <span>{selectedRequest.sender_name}<br /></span>
                          )}
                          {selectedRequest.sender_email}
                        </p>
                      </div>
                      <div>
                        <p className="text-muted-foreground">To</p>
                        <p className="font-medium">{selectedRequest.recipient_email}</p>
                      </div>
                      <div>
                        <p className="text-muted-foreground">Received</p>
                        <p className="font-medium">{formatDate(selectedRequest.received_at)}</p>
                      </div>
                      <div>
                        <p className="text-muted-foreground">Parsing Status</p>
                        <Badge variant={selectedRequest.status === 'complete' ? 'success' : 'warning'}>
                          {selectedRequest.status}
                        </Badge>
                      </div>
                    </div>
                  </div>

                  <Separator />

                  {/* Email Body */}
                  <div className="space-y-2">
                    <h3 className="font-semibold">Email Body</h3>
                    <pre className="whitespace-pre-wrap rounded-md bg-muted p-4 text-sm font-mono">
                      {selectedRequest.body}
                    </pre>
                  </div>

                  <Separator />

                  {/* Routes */}
                  {selectedRequest.routes.length > 0 && (
                    <>
                      <div className="space-y-3">
                        <h3 className="font-semibold">
                          Routes ({selectedRequest.routes.length})
                        </h3>
                        <div className="space-y-3">
                          {selectedRequest.routes.map((route) => (
                            <div
                              key={route.id}
                              className="rounded-lg border p-4 space-y-3"
                            >
                              <div className="flex items-center gap-2">
                                {getModeIcon(route.mode)}
                                <span className="font-medium">
                                  {route.origin_normalized || route.origin_raw}
                                </span>
                                <ArrowRight className="h-4 w-4 text-muted-foreground" />
                                <span className="font-medium">
                                  {route.destination_normalized || route.destination_raw}
                                </span>
                              </div>
                              <div className="grid grid-cols-2 gap-2 text-sm">
                                <div>
                                  <span className="text-muted-foreground">Mode: </span>
                                  <span className="font-medium uppercase">{route.mode}</span>
                                </div>
                                {route.container_size && (
                                  <div>
                                    <span className="text-muted-foreground">Container: </span>
                                    <span className="font-medium">
                                      {route.container_quantity}x {route.container_size}
                                    </span>
                                  </div>
                                )}
                                {route.weight_kg && (
                                  <div>
                                    <span className="text-muted-foreground">Weight: </span>
                                    <span className="font-medium">{route.weight_kg} kg</span>
                                  </div>
                                )}
                                {route.volume_cbm && (
                                  <div>
                                    <span className="text-muted-foreground">Volume: </span>
                                    <span className="font-medium">{route.volume_cbm} CBM</span>
                                  </div>
                                )}
                                {route.commodity && (
                                  <div className="col-span-2">
                                    <span className="text-muted-foreground">Commodity: </span>
                                    <span className="font-medium">{route.commodity}</span>
                                  </div>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                      <Separator />
                    </>
                  )}

                  {/* Activity Log */}
                  <div className="space-y-3">
                    <h3 className="font-semibold">Agent Activity</h3>
                    {selectedRequest.activity_log.length === 0 ? (
                      <p className="text-sm text-muted-foreground">No activity yet</p>
                    ) : (
                      <div className="space-y-2">
                        {selectedRequest.activity_log.map((activity) => (
                          <div
                            key={activity.id}
                            className="flex items-start gap-3 text-sm"
                          >
                            <div className="mt-1">
                              {activity.activity_type === 'error' ? (
                                <XCircle className="h-4 w-4 text-destructive" />
                              ) : activity.activity_type === 'clarification_needed' ? (
                                <AlertTriangle className="h-4 w-4 text-yellow-500" />
                              ) : activity.activity_type === 'quote_sent' ? (
                                <CheckCircle2 className="h-4 w-4 text-green-500" />
                              ) : (
                                <Clock className="h-4 w-4 text-muted-foreground" />
                              )}
                            </div>
                            <div className="flex-1">
                              <p>{activity.message}</p>
                              <p className="text-muted-foreground text-xs">
                                {formatDate(activity.created_at)}
                              </p>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </ScrollArea>
            </>
          ) : null}
        </SheetContent>
      </Sheet>
    </div>
  );
}
