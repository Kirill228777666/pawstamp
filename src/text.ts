export type L=(en:string,bm:string)=>string;
export const byLanguage=(malay:boolean):L=>(en,bm)=>malay?bm:en;
export const occasions=(l:L)=>[
  {key:'birthday',title:l('Birthday','Hari lahir'),invite:l('birthday','hari lahir'),message:l('Happy birthday, with love and a few paw prints.','Selamat hari lahir, penuh kasih daripada si comel.')},
  {key:'home',title:l('Adoption day','Hari pengangkatan'),invite:l('welcome-home','sambutan'),message:l('Welcome home. I’m so glad we found each other.','Selamat pulang. Gembiranya kita bertemu.')},
  {key:'remember',title:l('In memory','Dalam kenangan'),invite:l('remembrance','kenangan'),message:l('For all the quiet moments we shared. Always in my heart.','Mengenang saat indah bersama. Sentiasa di hati.')},
  {key:'thanks',title:l('Thank you','Terima kasih'),invite:l('thank-you','penghargaan'),message:l('Thank you for giving a little one a second chance.','Terima kasih kerana memberi si comel peluang kedua.')}
];
export const defaults=(l:L,occasion='')=>occasions(l).find(o=>o.key===occasion)?.message||l('Sending a little love your way.','Sedikit kasih buatmu.');
export const names=['Milo','Kopi','Luna'];
export const themes=(l:L)=>[l('Hibiscus','Bunga raya'),l('Sunshine','Mentari'),l('Bloom','Mekar')];
export const funds=(l:L)=>[
  {key:'kopi',photo:1,title:l('Kopi’s recovery','Pemulihan Kopi'),tag:l('Vet care · Penang shelter','Rawatan · Pusat perlindungan Pulau Pinang'),
   about:l('A shelter would use this fund for follow-up visits and treatment. Its finance lead would reconcile the clinic invoice before payout.','Dana ini untuk rawatan susulan di klinik. Pihak pusat perlindungan perlu mengesahkan invois klinik sebelum bayaran dibuat.')},
  {key:'luna',photo:2,title:l('Luna’s foster fund','Dana jagaan Luna'),tag:l('Daily care · Selangor rescuer','Penjagaan harian · Penyelamat Selangor'),
   about:l('A foster carer would receive support for day-to-day care through a verified partner. The partner checks the carer and their expense records.','Penjaga sementara mendapat bantuan harian melalui rakan yang disahkan. Rakan ini menyemak identiti penjaga dan rekod perbelanjaan.')},
  {key:'network',photo:0,title:l('Rescue network','Rangkaian penyelamat'),tag:l('Platform costs · PetFinder.my','Kos platform · PetFinder.my'),
   about:l('A possible fund for PetFinder.my to keep rescue listings and adoption tools online. This example does not imply a partnership.','Contoh dana bagi membantu PetFinder.my mengekalkan perkhidmatan penyenaraian haiwan dan pengangkatan. Tiada kerjasama rasmi.')}
];
export function errorText(reason:string,l:L){
  const msg:Record<string,string>={
    rate:l('Too many demo actions. Please wait one minute.','Terlalu banyak tindakan. Sila tunggu seminit.'),
    full:l('This demo ledger is full. Export the audit log or start a fresh private browser session.','Lejar demo penuh. Eksport log atau mulakan sesi peribadi baharu.'),
    closed:l('This entry is already closed. The totals have been refreshed.','Rekod ini telah ditutup. Jumlah telah dikemas kini.'),
    requote:l('The match changed. Check the updated total before trying again.','Jumlah padanan telah berubah. Semak jumlah baharu dan cuba lagi.'),
    amount:l('Enter RM 5 to RM 500, with at most two decimal places.','Masukkan RM 5 hingga RM 500 dengan maksimum dua tempat perpuluhan.'),
    type:l('Choose a readable JPG, PNG or WebP pet photo.','Pilih foto haiwan dalam format JPG, PNG atau WebP yang sah.'),
    dimensions:l('Use a photo at least 40 pixels per side, up to 40 megapixels and less than 10× as wide as tall or vice versa.','Gunakan gambar sekurang-kurangnya 40 piksel setiap sisi, sehingga 40 megapiksel dan nisbah sisi bawah 10:1.'),
    size:l('Choose a photo up to 16 MB.','Pilih foto sehingga 16 MB.'),
    storage:l('The album needs local storage. Save the image to your device instead.','Album perlukan storan setempat. Simpan imej pada peranti anda.'),
    conflict:l('This gift ID is already in use. Check the ledger first.','ID ini sudah digunakan. Semak lejar dahulu.'),
    empty:l('Please enter a name and a message.','Sila isi nama dan mesej.'),
    art:l('Could not load the artwork. Refresh the page and try again.','Grafik tidak dapat dimuatkan. Muat semula halaman dan cuba lagi.'),
  };
  return msg[reason]||l('The demo ledger is unavailable. Retry with the same details to avoid duplicates.','Lejar demo tidak tersedia. Cuba lagi dengan butiran yang sama untuk mengelakkan rekod berganda.');
}
