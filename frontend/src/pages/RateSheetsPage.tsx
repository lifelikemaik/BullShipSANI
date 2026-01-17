import { useEffect, useState, useRef, useCallback } from 'react';
import {
  Ship,
  Plane,
  FileSpreadsheet,
  Upload,
  Trash2,
  CheckCircle2,
  Loader2,
  Star,
  Play,
  XCircle,
  Clock,
  ArrowRight,
} from 'lucide-react';
import {
  getRateSheets,
  getRateSheet,
  uploadRateSheet,
  activateRateSheet,
  deleteRateSheet,
  parseRateSheet,
  type RateSheetListItem,
  type RateSheetDetail,
  type RateSheetMode,
  type ParsingStatus,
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
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';

function getModeIcon(mode: RateSheetMode) {
  switch (mode) {
    case 'sea':
      return <Ship className="h-4 w-4" />;
    case 'air':
      return <Plane className="h-4 w-4" />;
    default:
      return <FileSpreadsheet className="h-4 w-4" />;
  }
}

function getModeBadge(mode: RateSheetMode) {
  const labels: Record<RateSheetMode, string> = {
    sea: 'Sea',
    air: 'Air',
    both: 'Sea & Air',
  };
  return (
    <Badge variant="outline" className="gap-1">
      {getModeIcon(mode)}
      {labels[mode]}
    </Badge>
  );
}

function getParsingStatusBadge(status: ParsingStatus) {
  switch (status) {
    case 'pending':
      return (
        <Badge variant="secondary" className="gap-1">
          <Clock className="h-3 w-3" />
          Pending
        </Badge>
      );
    case 'parsing':
      return (
        <Badge variant="default" className="gap-1">
          <Loader2 className="h-3 w-3 animate-spin" />
          Parsing
        </Badge>
      );
    case 'parsed':
      return (
        <Badge variant="success" className="gap-1">
          <CheckCircle2 className="h-3 w-3" />
          Parsed
        </Badge>
      );
    case 'error':
      return (
        <Badge variant="destructive" className="gap-1">
          <XCircle className="h-3 w-3" />
          Error
        </Badge>
      );
  }
}

function formatDate(dateString: string) {
  return new Date(dateString).toLocaleDateString();
}

function formatFileSize(bytes: number | null) {
  if (!bytes) return '-';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatCurrency(value: string) {
  return `$${parseFloat(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function RateSheetsPage() {
  const [rateSheets, setRateSheets] = useState<RateSheetListItem[]>([]);
  const [selectedRateSheet, setSelectedRateSheet] = useState<RateSheetDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploadDialogOpen, setUploadDialogOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [activatingId, setActivatingId] = useState<number | null>(null);
  const [parsingId, setParsingId] = useState<number | null>(null);

  // Upload form state
  const [uploadName, setUploadName] = useState('');
  const [uploadDescription, setUploadDescription] = useState('');
  const [uploadMode, setUploadMode] = useState<RateSheetMode>('both');
  const [uploadCarrier, setUploadCarrier] = useState('');
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchRateSheets = useCallback(async () => {
    try {
      const data = await getRateSheets();
      setRateSheets(data);
    } catch (error) {
      console.error('Failed to fetch rate sheets:', error);
    }
  }, []);

  useEffect(() => {
    setLoading(true);
    fetchRateSheets().finally(() => setLoading(false));
  }, [fetchRateSheets]);

  // Poll for updates when any rate sheet is parsing
  useEffect(() => {
    const hasParsingSheet = rateSheets.some((rs) => rs.parsing_status === 'parsing');
    if (!hasParsingSheet) return;

    const interval = setInterval(() => {
      fetchRateSheets();
    }, 3000);

    return () => clearInterval(interval);
  }, [rateSheets, fetchRateSheets]);

  const handleRowClick = async (id: number) => {
    setDrawerOpen(true);
    setDetailLoading(true);
    try {
      const data = await getRateSheet(id);
      setSelectedRateSheet(data);
    } catch (error) {
      console.error('Failed to fetch rate sheet details:', error);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleUpload = async () => {
    if (!uploadFile || !uploadName) return;

    setUploading(true);
    try {
      await uploadRateSheet(uploadFile, {
        name: uploadName,
        description: uploadDescription || undefined,
        mode: uploadMode,
        carrier: uploadCarrier || undefined,
      });
      setUploadDialogOpen(false);
      resetUploadForm();
      fetchRateSheets();
    } catch (error) {
      console.error('Failed to upload rate sheet:', error);
    } finally {
      setUploading(false);
    }
  };

  const resetUploadForm = () => {
    setUploadName('');
    setUploadDescription('');
    setUploadMode('both');
    setUploadCarrier('');
    setUploadFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleActivate = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    setActivatingId(id);
    try {
      await activateRateSheet(id);
      setRateSheets(
        rateSheets.map((rs) => ({
          ...rs,
          is_active: rs.id === id,
        }))
      );
    } catch (error) {
      console.error('Failed to activate rate sheet:', error);
    } finally {
      setActivatingId(null);
    }
  };

  const handleParse = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    setParsingId(id);
    try {
      await parseRateSheet(id);
      // Update local state to show parsing
      setRateSheets(
        rateSheets.map((rs) =>
          rs.id === id ? { ...rs, parsing_status: 'parsing' as ParsingStatus } : rs
        )
      );
    } catch (error) {
      console.error('Failed to start parsing:', error);
    } finally {
      setParsingId(null);
    }
  };

  const handleDelete = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    if (!confirm('Are you sure you want to delete this rate sheet?')) return;
    try {
      await deleteRateSheet(id);
      setRateSheets(rateSheets.filter((rs) => rs.id !== id));
      if (selectedRateSheet?.id === id) {
        setDrawerOpen(false);
        setSelectedRateSheet(null);
      }
    } catch (error) {
      console.error('Failed to delete rate sheet:', error);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setUploadFile(file);
      if (!uploadName) {
        setUploadName(file.name.replace(/\.[^/.]+$/, ''));
      }
    }
  };

  const activeSheet = rateSheets.find((rs) => rs.is_active);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Rate Sheets</h1>
          <p className="text-muted-foreground">
            Manage rate sheets for freight quote calculations
          </p>
        </div>
        <Button onClick={() => setUploadDialogOpen(true)} className="gap-2">
          <Upload className="h-4 w-4" />
          Upload Rate Sheet
        </Button>
      </div>

      {activeSheet && (
        <div className="rounded-lg border border-green-500 bg-green-50 p-4">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="h-5 w-5 text-green-600" />
            <div>
              <p className="font-medium text-green-800">
                Active Rate Sheet: {activeSheet.name}
              </p>
              <p className="text-sm text-green-700">
                {activeSheet.carrier && `${activeSheet.carrier} - `}
                {activeSheet.sea_rate_count} sea routes, {activeSheet.air_rate_count} air routes
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="rounded-md border">
        {loading ? (
          <div className="flex items-center justify-center p-8">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        ) : rateSheets.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground">
            No rate sheets uploaded yet
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-[50px]"></TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Mode</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Rates</TableHead>
                <TableHead>Uploaded</TableHead>
                <TableHead className="w-[200px]">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rateSheets.map((rateSheet) => (
                <TableRow
                  key={rateSheet.id}
                  className={`cursor-pointer ${rateSheet.is_active ? 'bg-green-50' : ''}`}
                  onClick={() => handleRowClick(rateSheet.id)}
                >
                  <TableCell>
                    {rateSheet.is_active && (
                      <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
                    )}
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      <div>
                        <p className="font-medium">{rateSheet.name}</p>
                        {rateSheet.carrier && (
                          <p className="text-sm text-muted-foreground">
                            {rateSheet.carrier}
                          </p>
                        )}
                      </div>
                      {rateSheet.is_active && (
                        <Badge variant="success" className="ml-2">Active</Badge>
                      )}
                    </div>
                  </TableCell>
                  <TableCell>{getModeBadge(rateSheet.mode)}</TableCell>
                  <TableCell>{getParsingStatusBadge(rateSheet.parsing_status)}</TableCell>
                  <TableCell>
                    {rateSheet.parsing_status === 'parsed' ? (
                      <span className="text-sm">
                        {rateSheet.sea_rate_count} sea, {rateSheet.air_rate_count} air
                      </span>
                    ) : (
                      <span className="text-sm text-muted-foreground">-</span>
                    )}
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {formatDate(rateSheet.uploaded_at)}
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      {rateSheet.parsing_status === 'pending' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={(e) => handleParse(e, rateSheet.id)}
                          disabled={parsingId === rateSheet.id}
                          className="gap-1"
                        >
                          {parsingId === rateSheet.id ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                          ) : (
                            <Play className="h-4 w-4" />
                          )}
                          Parse
                        </Button>
                      )}
                      {rateSheet.parsing_status === 'error' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={(e) => handleParse(e, rateSheet.id)}
                          disabled={parsingId === rateSheet.id}
                          className="gap-1"
                        >
                          Retry
                        </Button>
                      )}
                      {!rateSheet.is_active && rateSheet.parsing_status === 'parsed' && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={(e) => handleActivate(e, rateSheet.id)}
                          disabled={activatingId === rateSheet.id}
                        >
                          {activatingId === rateSheet.id ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                          ) : (
                            'Set Active'
                          )}
                        </Button>
                      )}
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={(e) => handleDelete(e, rateSheet.id)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </div>

      {/* Rate Sheet Detail Drawer */}
      <Sheet open={drawerOpen} onOpenChange={setDrawerOpen}>
        <SheetContent className="w-full sm:max-w-2xl overflow-hidden flex flex-col">
          {detailLoading ? (
            <div className="flex items-center justify-center h-full">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : selectedRateSheet ? (
            <>
              <SheetHeader>
                <div className="flex items-center gap-2">
                  <SheetTitle>{selectedRateSheet.name}</SheetTitle>
                  {getParsingStatusBadge(selectedRateSheet.parsing_status)}
                  {selectedRateSheet.is_active && (
                    <Badge variant="success">Active</Badge>
                  )}
                </div>
                <SheetDescription>
                  {selectedRateSheet.description || selectedRateSheet.filename}
                </SheetDescription>
              </SheetHeader>

              <ScrollArea className="flex-1 -mx-6 px-6">
                <div className="space-y-6 pb-6">
                  {/* Error Banner */}
                  {selectedRateSheet.parsing_status === 'error' && selectedRateSheet.parsing_error && (
                    <div className="rounded-lg border border-red-500 bg-red-50 p-4">
                      <div className="flex items-start gap-3">
                        <XCircle className="h-5 w-5 text-red-600 mt-0.5" />
                        <div>
                          <p className="font-medium text-red-800">Parsing Error</p>
                          <p className="text-sm text-red-700 mt-1">
                            {selectedRateSheet.parsing_error}
                          </p>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Metadata */}
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <p className="text-muted-foreground">Mode</p>
                      <p className="font-medium">{getModeBadge(selectedRateSheet.mode)}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Carrier</p>
                      <p className="font-medium">{selectedRateSheet.carrier || '-'}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Uploaded</p>
                      <p className="font-medium">{formatDate(selectedRateSheet.uploaded_at)}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">File</p>
                      <p className="font-medium">
                        {selectedRateSheet.filename} ({formatFileSize(selectedRateSheet.file_size)})
                      </p>
                    </div>
                  </div>

                  {selectedRateSheet.parsing_status === 'parsed' && (
                    <>
                      <Separator />

                      {/* Parsed Rates */}
                      <Tabs defaultValue="sea" className="w-full">
                        <TabsList className="grid w-full grid-cols-3">
                          <TabsTrigger value="sea" className="gap-1">
                            <Ship className="h-4 w-4" />
                            Sea ({selectedRateSheet.sea_rates.length})
                          </TabsTrigger>
                          <TabsTrigger value="air" className="gap-1">
                            <Plane className="h-4 w-4" />
                            Air ({selectedRateSheet.air_rates.length})
                          </TabsTrigger>
                          <TabsTrigger value="aliases">
                            Aliases ({selectedRateSheet.location_aliases.length})
                          </TabsTrigger>
                        </TabsList>

                        <TabsContent value="sea" className="mt-4">
                          {selectedRateSheet.sea_rates.length === 0 ? (
                            <p className="text-sm text-muted-foreground text-center py-4">
                              No sea freight rates found
                            </p>
                          ) : (
                            <div className="space-y-2">
                              {selectedRateSheet.sea_rates.map((rate) => (
                                <div
                                  key={rate.id}
                                  className="rounded-lg border p-3 text-sm"
                                >
                                  <div className="flex items-center gap-2 font-medium">
                                    <Ship className="h-4 w-4 text-blue-500" />
                                    {rate.origin}
                                    <ArrowRight className="h-4 w-4 text-muted-foreground" />
                                    {rate.destination}
                                  </div>
                                  <div className="grid grid-cols-3 gap-2 mt-2 text-muted-foreground">
                                    <div>
                                      <span className="text-xs">20ft:</span>{' '}
                                      <span className="text-foreground font-medium">
                                        {formatCurrency(rate.price_20ft)}
                                      </span>
                                    </div>
                                    <div>
                                      <span className="text-xs">40ft:</span>{' '}
                                      <span className="text-foreground font-medium">
                                        {formatCurrency(rate.price_40ft)}
                                      </span>
                                    </div>
                                    <div>
                                      <span className="text-xs">Transit:</span>{' '}
                                      <span className="text-foreground font-medium">
                                        {rate.transit_days} days
                                      </span>
                                    </div>
                                  </div>
                                </div>
                              ))}
                            </div>
                          )}
                        </TabsContent>

                        <TabsContent value="air" className="mt-4">
                          {selectedRateSheet.air_rates.length === 0 ? (
                            <p className="text-sm text-muted-foreground text-center py-4">
                              No air freight rates found
                            </p>
                          ) : (
                            <div className="space-y-2">
                              {selectedRateSheet.air_rates.map((rate) => (
                                <div
                                  key={rate.id}
                                  className="rounded-lg border p-3 text-sm"
                                >
                                  <div className="flex items-center gap-2 font-medium">
                                    <Plane className="h-4 w-4 text-sky-500" />
                                    {rate.origin}
                                    <ArrowRight className="h-4 w-4 text-muted-foreground" />
                                    {rate.destination}
                                  </div>
                                  <div className="grid grid-cols-3 gap-2 mt-2 text-muted-foreground">
                                    <div>
                                      <span className="text-xs">Rate/kg:</span>{' '}
                                      <span className="text-foreground font-medium">
                                        {formatCurrency(rate.rate_per_kg)}
                                      </span>
                                    </div>
                                    <div>
                                      <span className="text-xs">Min:</span>{' '}
                                      <span className="text-foreground font-medium">
                                        {formatCurrency(rate.min_charge)}
                                      </span>
                                    </div>
                                    <div>
                                      <span className="text-xs">Transit:</span>{' '}
                                      <span className="text-foreground font-medium">
                                        {rate.transit_days} days
                                      </span>
                                    </div>
                                  </div>
                                </div>
                              ))}
                            </div>
                          )}
                        </TabsContent>

                        <TabsContent value="aliases" className="mt-4">
                          {selectedRateSheet.location_aliases.length === 0 ? (
                            <p className="text-sm text-muted-foreground text-center py-4">
                              No location aliases found
                            </p>
                          ) : (
                            <div className="space-y-1">
                              {selectedRateSheet.location_aliases.map((alias) => (
                                <div
                                  key={alias.id}
                                  className="flex items-center gap-2 text-sm py-1"
                                >
                                  <code className="bg-muted px-2 py-0.5 rounded text-xs">
                                    {alias.alias}
                                  </code>
                                  <ArrowRight className="h-3 w-3 text-muted-foreground" />
                                  <span>{alias.canonical_name}</span>
                                </div>
                              ))}
                            </div>
                          )}
                        </TabsContent>
                      </Tabs>
                    </>
                  )}
                </div>
              </ScrollArea>
            </>
          ) : null}
        </SheetContent>
      </Sheet>

      {/* Upload Dialog */}
      <Dialog open={uploadDialogOpen} onOpenChange={setUploadDialogOpen}>
        <DialogContent
          className="sm:max-w-md"
          onInteractOutside={(e) => e.preventDefault()}
        >
          <DialogHeader>
            <DialogTitle>Upload Rate Sheet</DialogTitle>
            <DialogDescription>
              Upload an Excel or CSV file containing freight rates
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="file">File</Label>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => fileInputRef.current?.click()}
                  className="flex-1 justify-start font-normal"
                >
                  <Upload className="mr-2 h-4 w-4" />
                  {uploadFile ? uploadFile.name : 'Choose file...'}
                </Button>
                <input
                  type="file"
                  accept=".xlsx,.xls,.csv"
                  ref={fileInputRef}
                  onChange={handleFileChange}
                  className="hidden"
                />
              </div>
            </div>
            <div className="grid gap-2">
              <Label htmlFor="name">Name</Label>
              <Input
                id="name"
                value={uploadName}
                onChange={(e) => setUploadName(e.target.value)}
                placeholder="Rate sheet name"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="description">Description (optional)</Label>
              <Input
                id="description"
                value={uploadDescription}
                onChange={(e) => setUploadDescription(e.target.value)}
                placeholder="Brief description"
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="grid gap-2">
                <Label htmlFor="mode">Mode</Label>
                <Select
                  value={uploadMode}
                  onValueChange={(v) => setUploadMode(v as RateSheetMode)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select mode" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="both">Sea & Air</SelectItem>
                    <SelectItem value="sea">Sea Only</SelectItem>
                    <SelectItem value="air">Air Only</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="grid gap-2">
                <Label htmlFor="carrier">Carrier (optional)</Label>
                <Input
                  id="carrier"
                  value={uploadCarrier}
                  onChange={(e) => setUploadCarrier(e.target.value)}
                  placeholder="Carrier name"
                />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setUploadDialogOpen(false);
                resetUploadForm();
              }}
            >
              Cancel
            </Button>
            <Button
              onClick={handleUpload}
              disabled={!uploadFile || !uploadName || uploading}
            >
              {uploading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Uploading...
                </>
              ) : (
                'Upload'
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
