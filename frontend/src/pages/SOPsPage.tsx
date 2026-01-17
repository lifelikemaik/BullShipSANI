import { useEffect, useState, useRef, useCallback } from 'react';
import {
  Ship,
  Plane,
  FileText,
  Upload,
  Trash2,
  CheckCircle2,
  Loader2,
  XCircle,
  Percent,
  Building2,
  Mail,
} from 'lucide-react';
import {
  getSOPs,
  getSOP,
  uploadSOP,
  deleteSOP,
  updateSOP,
  type SOPListItem,
  type SOP,
  type SOPModeRestriction,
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

function getModeIcon(mode: SOPModeRestriction | null) {
  switch (mode) {
    case 'sea':
      return <Ship className="h-4 w-4" />;
    case 'air':
      return <Plane className="h-4 w-4" />;
    default:
      return null;
  }
}

function getModeRestrictionBadge(mode: SOPModeRestriction | null) {
  if (!mode) {
    return (
      <Badge variant="outline" className="gap-1">
        All Modes
      </Badge>
    );
  }
  const labels: Record<SOPModeRestriction, string> = {
    sea: 'Sea Only',
    air: 'Air Only',
  };
  return (
    <Badge variant="secondary" className="gap-1">
      {getModeIcon(mode)}
      {labels[mode]}
    </Badge>
  );
}

function formatDate(dateString: string) {
  return new Date(dateString).toLocaleDateString();
}

function formatDiscount(discount: string | null) {
  if (!discount) return '-';
  return `${parseFloat(discount)}%`;
}

export function SOPsPage() {
  const [sops, setSOPs] = useState<SOPListItem[]>([]);
  const [selectedSOP, setSelectedSOP] = useState<SOP | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploadDialogOpen, setUploadDialogOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  // Upload form state
  const [uploadCustomerName, setUploadCustomerName] = useState('');
  const [uploadCustomerEmail, setUploadCustomerEmail] = useState('');
  const [uploadAccountType, setUploadAccountType] = useState('');
  const [uploadModeRestriction, setUploadModeRestriction] = useState<SOPModeRestriction | ''>('');
  const [uploadDiscountPercent, setUploadDiscountPercent] = useState('');
  const [uploadMarginPercent, setUploadMarginPercent] = useState('');
  const [uploadRulesText, setUploadRulesText] = useState('');
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const fetchSOPs = useCallback(async () => {
    try {
      const data = await getSOPs();
      setSOPs(data);
    } catch (error) {
      console.error('Failed to fetch SOPs:', error);
    }
  }, []);

  useEffect(() => {
    setLoading(true);
    fetchSOPs().finally(() => setLoading(false));
  }, [fetchSOPs]);

  const handleRowClick = async (id: number) => {
    setDrawerOpen(true);
    setDetailLoading(true);
    try {
      const data = await getSOP(id);
      setSelectedSOP(data);
    } catch (error) {
      console.error('Failed to fetch SOP details:', error);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleUpload = async () => {
    if (!uploadCustomerName || !uploadCustomerEmail) return;

    setUploading(true);
    try {
      await uploadSOP(
        {
          customer_name: uploadCustomerName,
          customer_email: uploadCustomerEmail,
          account_type: uploadAccountType || undefined,
          mode_restriction: uploadModeRestriction || undefined,
          discount_percent: uploadDiscountPercent ? parseFloat(uploadDiscountPercent) : undefined,
          margin_percent: uploadMarginPercent ? parseFloat(uploadMarginPercent) : undefined,
          rules_text: uploadRulesText || undefined,
        },
        uploadFile || undefined
      );
      setUploadDialogOpen(false);
      resetUploadForm();
      fetchSOPs();
    } catch (error) {
      console.error('Failed to create SOP:', error);
    } finally {
      setUploading(false);
    }
  };

  const resetUploadForm = () => {
    setUploadCustomerName('');
    setUploadCustomerEmail('');
    setUploadAccountType('');
    setUploadModeRestriction('');
    setUploadDiscountPercent('');
    setUploadMarginPercent('');
    setUploadRulesText('');
    setUploadFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleToggleActive = async (e: React.MouseEvent, sop: SOPListItem) => {
    e.stopPropagation();
    try {
      await updateSOP(sop.id, { is_active: !sop.is_active });
      setSOPs(sops.map((s) => (s.id === sop.id ? { ...s, is_active: !s.is_active } : s)));
    } catch (error) {
      console.error('Failed to toggle SOP status:', error);
    }
  };

  const handleDelete = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    if (!confirm('Are you sure you want to delete this SOP?')) return;
    try {
      await deleteSOP(id);
      setSOPs(sops.filter((s) => s.id !== id));
      if (selectedSOP?.id === id) {
        setDrawerOpen(false);
        setSelectedSOP(null);
      }
    } catch (error) {
      console.error('Failed to delete SOP:', error);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setUploadFile(file);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Customer SOPs</h1>
          <p className="text-muted-foreground">
            Manage customer-specific Standard Operating Procedures for quotations
          </p>
        </div>
        <Button onClick={() => setUploadDialogOpen(true)} className="gap-2">
          <Upload className="h-4 w-4" />
          Add SOP
        </Button>
      </div>

      <div className="rounded-md border">
        {loading ? (
          <div className="flex items-center justify-center p-8">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        ) : sops.length === 0 ? (
          <div className="p-8 text-center text-muted-foreground">
            No SOPs configured yet
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-[50px]"></TableHead>
                <TableHead>Customer</TableHead>
                <TableHead>Email</TableHead>
                <TableHead>Mode</TableHead>
                <TableHead>Discount</TableHead>
                <TableHead>Created</TableHead>
                <TableHead className="w-[150px]">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {sops.map((sop) => (
                <TableRow
                  key={sop.id}
                  className={`cursor-pointer ${sop.is_active ? '' : 'opacity-50'}`}
                  onClick={() => handleRowClick(sop.id)}
                >
                  <TableCell>
                    {sop.is_active ? (
                      <CheckCircle2 className="h-4 w-4 text-green-500" />
                    ) : (
                      <XCircle className="h-4 w-4 text-muted-foreground" />
                    )}
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      <Building2 className="h-4 w-4 text-muted-foreground" />
                      <div>
                        <p className="font-medium">{sop.customer_name}</p>
                        {sop.account_type && (
                          <p className="text-sm text-muted-foreground">
                            {sop.account_type}
                          </p>
                        )}
                      </div>
                    </div>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-1 text-sm">
                      <Mail className="h-3 w-3 text-muted-foreground" />
                      {sop.customer_email}
                    </div>
                  </TableCell>
                  <TableCell>{getModeRestrictionBadge(sop.mode_restriction)}</TableCell>
                  <TableCell>
                    {sop.discount_percent ? (
                      <Badge variant="success" className="gap-1">
                        <Percent className="h-3 w-3" />
                        {formatDiscount(sop.discount_percent)} off
                      </Badge>
                    ) : (
                      <span className="text-sm text-muted-foreground">Standard</span>
                    )}
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {formatDate(sop.created_at)}
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={(e) => handleToggleActive(e, sop)}
                      >
                        {sop.is_active ? 'Disable' : 'Enable'}
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={(e) => handleDelete(e, sop.id)}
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

      {/* SOP Detail Drawer */}
      <Sheet open={drawerOpen} onOpenChange={setDrawerOpen}>
        <SheetContent className="w-full sm:max-w-2xl overflow-hidden flex flex-col">
          {detailLoading ? (
            <div className="flex items-center justify-center h-full">
              <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
          ) : selectedSOP ? (
            <>
              <SheetHeader>
                <div className="flex items-center gap-2">
                  <SheetTitle>{selectedSOP.customer_name}</SheetTitle>
                  {selectedSOP.is_active ? (
                    <Badge variant="success">Active</Badge>
                  ) : (
                    <Badge variant="secondary">Inactive</Badge>
                  )}
                </div>
                <SheetDescription>
                  {selectedSOP.customer_email}
                  {selectedSOP.account_type && ` - ${selectedSOP.account_type}`}
                </SheetDescription>
              </SheetHeader>

              <ScrollArea className="flex-1 -mx-6 px-6">
                <div className="space-y-6 pb-6">
                  {/* Metadata */}
                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <p className="text-muted-foreground">Mode Restriction</p>
                      <p className="font-medium mt-1">
                        {getModeRestrictionBadge(selectedSOP.mode_restriction)}
                      </p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Discount</p>
                      <p className="font-medium">
                        {selectedSOP.discount_percent
                          ? `${formatDiscount(selectedSOP.discount_percent)} off base rate`
                          : 'None'}
                      </p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Margin Override</p>
                      <p className="font-medium">
                        {selectedSOP.margin_percent
                          ? `${formatDiscount(selectedSOP.margin_percent)}`
                          : 'Default (15%)'}
                      </p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Document</p>
                      <p className="font-medium">
                        {selectedSOP.filename ? (
                          <span className="flex items-center gap-1">
                            <FileText className="h-4 w-4" />
                            {selectedSOP.filename}
                          </span>
                        ) : (
                          'No document uploaded'
                        )}
                      </p>
                    </div>
                  </div>

                  <Separator />

                  {/* Volume Discounts */}
                  {selectedSOP.volume_discounts && selectedSOP.volume_discounts.length > 0 && (
                    <div>
                      <h4 className="font-medium mb-2">Volume Discounts</h4>
                      <div className="space-y-1 text-sm">
                        {selectedSOP.volume_discounts.map((tier, idx) => (
                          <div key={idx} className="flex items-center gap-2">
                            <Badge variant="outline">
                              {tier.min_containers}
                              {tier.max_containers ? `-${tier.max_containers}` : '+'} containers
                            </Badge>
                            <span className="text-green-600">
                              {formatDiscount(tier.discount_percent)} discount
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Restrictions */}
                  {(selectedSOP.allowed_origins || selectedSOP.allowed_destinations) && (
                    <div>
                      <h4 className="font-medium mb-2">Restrictions</h4>
                      <div className="space-y-2 text-sm">
                        {selectedSOP.allowed_origins && (
                          <div>
                            <span className="text-muted-foreground">Allowed Origins:</span>{' '}
                            {selectedSOP.allowed_origins.join(', ')}
                          </div>
                        )}
                        {selectedSOP.allowed_destinations && (
                          <div>
                            <span className="text-muted-foreground">Allowed Destinations:</span>{' '}
                            {selectedSOP.allowed_destinations.join(', ')}
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Special Fees */}
                  {selectedSOP.special_fees && selectedSOP.special_fees.length > 0 && (
                    <div>
                      <h4 className="font-medium mb-2">Special Fees</h4>
                      <div className="space-y-1 text-sm">
                        {selectedSOP.special_fees.map((fee, idx) => (
                          <div key={idx} className="flex items-center gap-2">
                            <Badge variant="secondary">{fee.condition}</Badge>
                            <span>${parseFloat(fee.fee_amount).toFixed(2)}</span>
                            {fee.description && (
                              <span className="text-muted-foreground">({fee.description})</span>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Rules Text */}
                  {selectedSOP.rules_text && (
                    <div>
                      <h4 className="font-medium mb-2">Rules & Notes</h4>
                      <div className="rounded-lg border p-3 text-sm whitespace-pre-wrap bg-muted/50">
                        {selectedSOP.rules_text}
                      </div>
                    </div>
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
          className="sm:max-w-lg"
          onInteractOutside={(e) => e.preventDefault()}
        >
          <DialogHeader>
            <DialogTitle>Add Customer SOP</DialogTitle>
            <DialogDescription>
              Create a new Standard Operating Procedure for a customer
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4 max-h-[60vh] overflow-y-auto">
            <div className="grid gap-2">
              <Label htmlFor="customer_name">Customer Name *</Label>
              <Input
                id="customer_name"
                value={uploadCustomerName}
                onChange={(e) => setUploadCustomerName(e.target.value)}
                placeholder="e.g., Global Imports Ltd"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="customer_email">Customer Email *</Label>
              <Input
                id="customer_email"
                type="email"
                value={uploadCustomerEmail}
                onChange={(e) => setUploadCustomerEmail(e.target.value)}
                placeholder="e.g., sarah.chen@globalimports.com"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="account_type">Account Type</Label>
              <Input
                id="account_type"
                value={uploadAccountType}
                onChange={(e) => setUploadAccountType(e.target.value)}
                placeholder="e.g., Strategic Partner, Premium Air"
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="grid gap-2">
                <Label htmlFor="mode_restriction">Mode Restriction</Label>
                <Select
                  value={uploadModeRestriction || 'none'}
                  onValueChange={(v) => setUploadModeRestriction(v === 'none' ? '' : v as SOPModeRestriction)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="No restriction" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="none">No Restriction</SelectItem>
                    <SelectItem value="sea">Sea Only</SelectItem>
                    <SelectItem value="air">Air Only</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="grid gap-2">
                <Label htmlFor="discount_percent">Discount %</Label>
                <Input
                  id="discount_percent"
                  type="number"
                  min="0"
                  max="100"
                  step="0.1"
                  value={uploadDiscountPercent}
                  onChange={(e) => setUploadDiscountPercent(e.target.value)}
                  placeholder="e.g., 10"
                />
              </div>
            </div>
            <div className="grid gap-2">
              <Label htmlFor="margin_percent">Margin Override %</Label>
              <Input
                id="margin_percent"
                type="number"
                min="0"
                max="100"
                step="0.1"
                value={uploadMarginPercent}
                onChange={(e) => setUploadMarginPercent(e.target.value)}
                placeholder="Leave empty for default 15%"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="rules_text">Rules & Notes</Label>
              <textarea
                id="rules_text"
                className="flex min-h-[80px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                value={uploadRulesText}
                onChange={(e) => setUploadRulesText(e.target.value)}
                placeholder="Enter any specific rules or notes for this customer..."
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="file">SOP Document (optional)</Label>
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
                  accept=".docx,.doc,.pdf,.txt"
                  ref={fileInputRef}
                  onChange={handleFileChange}
                  className="hidden"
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
              disabled={!uploadCustomerName || !uploadCustomerEmail || uploading}
            >
              {uploading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Creating...
                </>
              ) : (
                'Create SOP'
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
