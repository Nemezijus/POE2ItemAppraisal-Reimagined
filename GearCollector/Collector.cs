using System;
using System.IO;
using System.Web.Script.Serialization;
using System.Collections.Generic;
using System.Text.RegularExpressions;
using System.Diagnostics;
using System.Drawing;
using System.Windows.Forms;
using System.Reflection;
using System.Runtime.InteropServices;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;
class Start {
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode)] static extern bool SetDllDirectory(string path);
    [STAThread] static void Main(string[] args) {
        string path=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),@"Microsoft Office\root\Office16\ADDINS\Microsoft Power Query for Excel Integrated\bin");
        SetDllDirectory(path);
        AppDomain.CurrentDomain.AssemblyResolve += delegate(object sender, ResolveEventArgs e) {
            var n=new AssemblyName(e.Name).Name;
            return n=="Microsoft.Web.WebView2.Core" || n=="Microsoft.Web.WebView2.WinForms" ? Assembly.LoadFrom(Path.Combine(path,n+".dll")) : null;
        };
        Application.EnableVisualStyles();
        Application.Run(new Collector());
    }
}
class Collector:Form{
    WebView2 view=new WebView2();
    readonly string root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Touchstone");
    const string league="https://poe.ninja/poe2/builds/conquerorsofwraeclast";
    string folder,asc,roster;
    ComboBox picker=new ComboBox{Dock=DockStyle.Left,Width=190,DropDownStyle=ComboBoxStyle.DropDownList,Font=new Font("Segoe UI",11)};
    void StartList(){
        asc=(string)picker.SelectedItem;
        roster=league+"?class="+Uri.EscapeDataString(asc).Replace("%20","+");
        folder=asc=="Infiltrator"?Path.Combine(root,asc):Path.Combine(root,"Gear",asc);
        Directory.CreateDirectory(Path.Combine(folder,"profiles"));
        links.Clear();skipped.Clear();fill.Enabled=next.Enabled=false;
        Note("Opening "+asc+"…");
        if(view.CoreWebView2!=null)view.CoreWebView2.Navigate(roster);
    }
    bool NeedsUpdate(string file){
        if(!File.Exists(file))return false;
        try{
            var saved=json.Deserialize<Dictionary<string,object>>(File.ReadAllText(file));
            return !saved.ContainsKey("setsChecked")||saved.ContainsKey("missingTierCount");
        }
        catch{return false;}
    }
    List<string> links=new List<string>();
    HashSet<string> skipped=new HashSet<string>();
    Button next, fill;
    string ProfileHash(string url){
        string path=Uri.UnescapeDataString(new Uri(url).AbsolutePath).TrimEnd('/');
        using(var sha=System.Security.Cryptography.SHA256.Create()){
            return BitConverter.ToString(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes("touchstone-infiltrator-v1/"+path))).Replace("-","").ToLowerInvariant();
        }
    }
    void Next(bool revisit){
        if(view.CoreWebView2==null)return;
        if(view.Source!=null && view.Source.AbsoluteUri.StartsWith(league+"/character/"))
            skipped.Add(ProfileHash(view.Source.AbsoluteUri));
        foreach(string url in links){
            string file=Path.Combine(folder,"profiles",ProfileHash(url)+".json");
            if(skipped.Contains(ProfileHash(url))||(revisit?!NeedsUpdate(file):File.Exists(file)))continue;
            if(!revisit && Directory.GetFiles(Path.GetDirectoryName(file),"*.json").Length>=100){Note("100 / 100 · Open Report");return;}
            fill.Enabled=next.Enabled=false;
            var unlock=new Timer{Interval=14000};
            unlock.Tick+=(s,e)=>{unlock.Stop();unlock.Dispose();fill.Enabled=next.Enabled=true;};
            unlock.Start();
            Note("Opening "+asc+"…");
            view.CoreWebView2.Navigate(url);
            return;
        }
        Note(links.Count==0?"Open List to select a character.":revisit?"No more flagged profiles.":"End of list. Open Report.");
    }
    JavaScriptSerializer json=new JavaScriptSerializer();
    Button ControlButton(string title, EventHandler click){
        Button b=new Button{Text=title,Dock=DockStyle.Right,Width=78,FlatStyle=FlatStyle.Flat,
            BackColor=Color.FromArgb(32,46,58),ForeColor=Color.FromArgb(126,226,194),Font=new Font("Segoe UI",10,FontStyle.Bold)};
        b.FlatAppearance.BorderSize=0;
        b.Click+=click;
        return b;
    }
    void ShowReport(object sender,EventArgs args){
        try{Process.Start(new ProcessStartInfo("python.exe","report.py \""+asc+"\""){UseShellExecute=false,CreateNoWindow=true});}
        catch{Note("Unable to run report.py");}
    }
    void Receive(object sender,CoreWebView2WebMessageReceivedEventArgs e){
        if(!e.Source.StartsWith(league))return;
        try{
            string msg=e.TryGetWebMessageAsString();
            if(msg.Length>80000)return;
            var evt=json.Deserialize<Dictionary<string,object>>(msg);
            if((string)evt["asc"]!=asc)return;
            if((string)evt["kind"]=="links" && Uri.UnescapeDataString(new Uri(e.Source).Query.Replace("+"," "))=="?class="+asc){
                links.Clear();
                foreach(string url in (System.Collections.IEnumerable)evt["data"]){
                    if(url.StartsWith(league+"/character/") && new Uri(url).AbsolutePath.StartsWith("/poe2/builds/conquerorsofwraeclast/character/") && links.Count<100)links.Add(url);
                }
                fill.Enabled=next.Enabled=links.Count>0;
                int old=links.FindAll(u=>NeedsUpdate(Path.Combine(folder,"profiles",ProfileHash(u)+".json"))).Count;
                Note(links.Count+" listed   ·   "+Directory.GetFiles(Path.Combine(folder,"profiles"),"*.json").Length+"/100 saved"+(old>0?"   ·   "+old+" need repair":""));
                return;
            }
            if(!e.Source.StartsWith(league+"/character/"))return;
            if((string)evt["kind"]=="status"){Note((string)evt["data"]);return;}
            var data=(Dictionary<string,object>)evt["data"];
            var id=(string)data["id"];
            if(!Regex.IsMatch(id,"^[a-f0-9]{64}$")||ProfileHash(view.Source.AbsoluteUri)!=id)return;
            string dest=Path.Combine(folder,"profiles");
            Directory.CreateDirectory(dest);
            string file=Path.Combine(dest,id+".json");
            bool exists=File.Exists(file);
            int count=Directory.GetFiles(dest,"*.json").Length;
            if(!exists&&count>=100){Note("100 / 100   ·   Complete. Open Report.");return;}
            var items=(System.Collections.IEnumerable)data["items"];
            int n=0,rare=0,second=0;
            var missing=new List<string>();
            if(!true.Equals(data["setsChecked"]))return;
            var slots=new HashSet<string>();
            foreach(Dictionary<string,object> item in items){
                string slot=(string)item["slot"];
                int set=(int)item["set"];
                if(!slots.Add(set+"/"+slot)||((slot=="Weapon"||slot=="Offhand")?(set!=1&&set!=2):set!=0))return;
                if(set==2)second++;
                if(item.ContainsKey("tierMissing")&&true.Equals(item["tierMissing"]))
                    missing.Add(slot+(set==0?"":set==1?" I":" II"));
                n++;
                if((string)item["color"]=="rgb(255, 255, 117)")rare++;
            }
            if(n-second<5||n>12)return;
            if(missing.Count>0){
                data["missingTierCount"]=missing.Count;
                if(exists){
                    var prior=json.Deserialize<Dictionary<string,object>>(File.ReadAllText(file));
                    if(!prior.ContainsKey("missingTierCount")||(int)prior["missingTierCount"]<=missing.Count){
                        Note("Kept previous save · Missing tiers on "+string.Join(", ",missing)+" · Retry");
                        return;
                    }
                }
            }
            data["seenUtc"]=DateTime.UtcNow.ToString("o");
            data["ascendancy"]=asc;
            data["league"]="Conquerors of Wraeclast";
            string temp=file+".tmp";
            File.WriteAllText(temp,json.Serialize(data));
            if(exists)File.Replace(temp,file,NeedsUpdate(file)&&!File.Exists(file+".original")?file+".original":null);else {File.Move(temp,file);count++;}
            fill.Enabled=links.Count>0;next.Enabled=fill.Enabled && count<100;
            if(missing.Count>0){
                Note("Partial "+count+"/100 · No tiers on "+string.Join(", ",missing)+" · Retry or Repair later");
                return;
            }
            status.ForeColor=Color.FromArgb(126,226,194);
            Note(string.Format("{0}   ·   {1}/100   ·   {2} items · {3} rare · II × {4}",exists?"Updated":"Saved",count,n,rare,second));
        }catch(Exception ex){Note("Could not save this page. "+ex.Message);}
    }
    Label status=new Label();
    public Collector(){
        Text="Touchstone   /   Gear Collector";
        MinimumSize=new Size(1120,680);
        Size=new Size(1240,880);
        BackColor=Color.FromArgb(17,22,30);
        status.Dock=DockStyle.Top;status.Height=48;status.ForeColor=Color.Wheat;
        status.Font=new Font("Segoe UI",11,FontStyle.Bold);
        status.TextAlign=ContentAlignment.MiddleLeft;
        status.Text="   Opening profile…";
        view.Dock=DockStyle.Fill;
        var bar=new Panel{Dock=DockStyle.Top,Height=48};
        status.Dock=DockStyle.Fill;
        bar.Controls.Add(status);
        picker.Items.AddRange(File.ReadAllLines("classes.txt"));
        picker.SelectedItem="Infiltrator";
        picker.SelectedIndexChanged+=(s,e)=>StartList();
        bar.Controls.Add(picker);
        fill=ControlButton("Repair",(s,e)=>Next(true));bar.Controls.Add(fill);
        bar.Controls.Add(ControlButton("Retry",async (s,e)=>{if(view.CoreWebView2!=null)await view.ExecuteScriptAsync("window.__touchstoneRetry?.()");}));
        bar.Controls.Add(ControlButton("Report",ShowReport));
        bar.Controls.Add(ControlButton("List",(s,e)=>StartList()));
        next=ControlButton("Next  →",(s,e)=>Next(false));
        next.ForeColor=Color.Wheat;
        fill.Enabled=next.Enabled=false;
        bar.Controls.Add(next);
        Controls.Add(view);Controls.Add(bar);
        Shown+=Open;
    }
    void Note(string s){
        if(!s.StartsWith("Saved")&&!s.StartsWith("Updated"))status.ForeColor=Color.Wheat;
        status.Text="   "+s;
    }
    async void Open(object sender, EventArgs args){
        try{
            Directory.CreateDirectory(Path.Combine(root,"Gear"));
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(root,"Gear","Browser"));
            await view.EnsureCoreWebView2Async(env);
            var core=view.CoreWebView2;
            core.Settings.IsPasswordAutosaveEnabled=false;
            core.Settings.IsGeneralAutofillEnabled=false;
            core.NewWindowRequested+=(s,e)=>e.Handled=true;
            core.NavigationStarting+=(s,e)=>{if(!e.Uri.StartsWith(league)) e.Cancel=true;};
            core.WebMessageReceived+=Receive;
            core.NavigationCompleted+=async(s,e)=>{
                if(!e.IsSuccess||!core.Source.StartsWith(league)){Note(e.WebErrorStatus.ToString());return;}
                await core.ExecuteScriptAsync("window.touchstoneClass="+json.Serialize(asc)+";"+File.ReadAllText("reader.js"));
            };
            core.PermissionRequested+=(s,e)=>e.State=CoreWebView2PermissionState.Deny;
            core.DownloadStarting+=(s,e)=>e.Cancel=true;
            StartList();
        }catch(Exception e){Note(e.ToString());}
    }
}

