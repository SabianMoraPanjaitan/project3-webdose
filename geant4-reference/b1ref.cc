// B1 reference: 511 keV photons into a 30 cm water box, simplified physics.
// Every electron stops where it is born, so only photons travel.
//
//   ./b1ref run    <photons> <seed> <out.json> [threads] [cutoff in keV, for testing only]
//   ./b1ref tables <out.csv>
#include "G4Box.hh"
#include "G4ComptonScattering.hh"
#include "G4Electron.hh"
#include "G4EmCalculator.hh"
#include "G4EmParameters.hh"
#include "G4Event.hh"
#include "G4Gamma.hh"
#include "G4LogicalVolume.hh"
#include "G4NistManager.hh"
#include "G4PVPlacement.hh"
#include "G4PVReplica.hh"
#include "G4ParticleGun.hh"
#include "G4PhotoElectricEffect.hh"
#include "G4PhysicalConstants.hh"
#include "G4Positron.hh"
#include "G4ProcessManager.hh"
#include "G4ProcessTable.hh"
#include "G4ProductionCutsTable.hh"
#include "G4Run.hh"
#include "G4RunManagerFactory.hh"
#include "G4Step.hh"
#include "G4SystemOfUnits.hh"
#include "G4UserEventAction.hh"
#include "G4UserLimits.hh"
#include "G4UserRunAction.hh"
#include "G4UserSpecialCuts.hh"
#include "G4UserSteppingAction.hh"
#include "G4Version.hh"
#include "G4VEmModel.hh"
#include "G4VEmProcess.hh"
#include "G4VUserActionInitialization.hh"
#include "G4VUserDetectorConstruction.hh"
#include "G4VUserPhysicsList.hh"
#include "G4VUserPrimaryGeneratorAction.hh"
#include "Randomize.hh"
#include <array>
#include <chrono>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <string>

constexpr int kSlices = 30;                   // 30 slices of 1 cm
const G4double kBox = 30 * cm, kBeam = 10 * cm, kGap = 1 * mm;
G4double gCutoff = 10 * keV;                 // only changed to test that the cutoff works
const G4double kEnergy = electron_mass_c2;    // 510.99891 keV in this Geant4
const std::array<int, 3> kProfile = {5, 15, 25};  // slices that start at 5, 15 and 25 cm
using Slices = std::array<double, kSlices>;

// ---------- the box ----------
struct Detector : G4VUserDetectorConstruction {
  G4VPhysicalVolume* Construct() override {
    auto nist = G4NistManager::Instance();
    auto water = nist->FindOrBuildMaterial("G4_WATER");
    auto vacuum = nist->FindOrBuildMaterial("G4_Galactic");
    auto worldL = new G4LogicalVolume(new G4Box("World", 25 * cm, 25 * cm, 25 * cm), vacuum, "World");
    auto world = new G4PVPlacement(nullptr, {}, worldL, "World", nullptr, false, 0, true);
    auto boxL = new G4LogicalVolume(new G4Box("Box", kBox / 2, kBox / 2, kBox / 2), water, "Box");
    new G4PVPlacement(nullptr, {}, boxL, "Box", worldL, false, 0, true);
    auto sliceL = new G4LogicalVolume(new G4Box("Slice", kBox / 2, kBox / 2, kBox / kSlices / 2), water, "Slice");
    new G4PVReplica("Slice", sliceL, boxL, kZAxis, kSlices, kBox / kSlices);
    // photons at or below 10 keV stop and leave their energy there
    auto limits = new G4UserLimits(DBL_MAX, DBL_MAX, DBL_MAX, gCutoff);
    boxL->SetUserLimits(limits);
    sliceL->SetUserLimits(limits);
    return world;
  }
};

// ---------- the physics ----------
struct Physics : G4VUserPhysicsList {
  Physics() {
    auto p = G4EmParameters::Instance();
    p->SetApplyCuts(true);   // electrons below the cut are not made, their energy stays on the spot
    p->SetFluo(false);
    p->SetAuger(false);
    p->SetPixe(false);
    p->SetVerbose(0);
  }
  void ConstructParticle() override { G4Gamma::Gamma(); G4Electron::Electron(); G4Positron::Positron(); }
  void ConstructProcess() override {
    AddTransportation();
    auto pm = G4Gamma::Gamma()->GetProcessManager();
    pm->AddDiscreteProcess(new G4PhotoElectricEffect);  // default model: G4PEEffectFluoModel
    pm->AddDiscreteProcess(new G4ComptonScattering);    // default model: G4KleinNishinaCompton
    pm->AddDiscreteProcess(new G4UserSpecialCuts);      // applies the 10 keV limit
    // no Rayleigh. Electrons get no physics: if one is ever made, it moves and we count it.
  }
  void SetCuts() override {
    SetCutValue(1 * mm, "gamma");
    SetCutValue(100 * m, "e-");
    SetCutValue(100 * m, "e+");
  }
};

// ---------- what we count ----------
struct Counts : G4Run {
  Slices e{}, e2{}, first{};                                  // energy, energy squared, first hits
  std::array<std::array<double, 30>, 3> px{}, py{};           // sideways profiles
  double escaped = 0, borderEnergy = 0, cutEnergy = 0;
  double nCompton = 0, nPhoto = 0, nCut = 0, nEscaped = 0, nElectronSteps = 0, nOther = 0;
  void Merge(const G4Run* r) override {
    auto o = static_cast<const Counts*>(r);
    for (int i = 0; i < kSlices; ++i) { e[i] += o->e[i]; e2[i] += o->e2[i]; first[i] += o->first[i]; }
    for (int k = 0; k < 3; ++k) for (int i = 0; i < 30; ++i) { px[k][i] += o->px[k][i]; py[k][i] += o->py[k][i]; }
    escaped += o->escaped; borderEnergy += o->borderEnergy; cutEnergy += o->cutEnergy;
    nCompton += o->nCompton; nPhoto += o->nPhoto; nCut += o->nCut; nEscaped += o->nEscaped;
    nElectronSteps += o->nElectronSteps; nOther += o->nOther;
    G4Run::Merge(r);
  }
};
inline Counts* Now() { return static_cast<Counts*>(G4RunManager::GetRunManager()->GetNonConstCurrentRun()); }

struct EventAction : G4UserEventAction {
  Slices e{};
  bool hit = false;
  void BeginOfEventAction(const G4Event*) override { e.fill(0); hit = false; }
  void EndOfEventAction(const G4Event*) override {
    auto c = Now();
    for (int i = 0; i < kSlices; ++i) if (e[i] > 0) { c->e[i] += e[i]; c->e2[i] += e[i] * e[i]; }
  }
};

struct SteppingAction : G4UserSteppingAction {
  EventAction* ev;
  explicit SteppingAction(EventAction* a) : ev(a) {}
  void UserSteppingAction(const G4Step* s) override {
    auto c = Now();
    auto track = s->GetTrack();
    if (track->GetDefinition() != G4Gamma::Gamma()) c->nElectronSteps++;
    auto pre = s->GetPreStepPoint();
    auto post = s->GetPostStepPoint();
    if (pre->GetPhysicalVolume()->GetName() != "Slice") return;  // the 1 mm of vacuum before the box
    const int i = pre->GetTouchableHandle()->GetReplicaNumber(0);
    const double dep = s->GetTotalEnergyDeposit() / keV;
    const bool border = post->GetStepStatus() == fGeomBoundary;
    if (dep > 0) {
      if (border) c->borderEnergy += dep;
      ev->e[i] += dep;
      const auto p = post->GetPosition();
      for (int k = 0; k < 3; ++k) if (i == kProfile[k]) {
        const int ix = std::min(29, std::max(0, int((p.x() + kBox / 2) / cm)));
        const int iy = std::min(29, std::max(0, int((p.y() + kBox / 2) / cm)));
        if (std::abs(p.y()) < 2 * cm) c->px[k][ix] += dep;
        if (std::abs(p.x()) < 2 * cm) c->py[k][iy] += dep;
      }
    }
    if (border) {
      if (post->GetPhysicalVolume()->GetName() == "World") {  // left the box, can't come back
        c->escaped += post->GetKineticEnergy() / keV;
        c->nEscaped++;
        track->SetTrackStatus(fStopAndKill);
      }
      return;
    }
    const auto& name = post->GetProcessDefinedStep()->GetProcessName();
    if (name == "compt") c->nCompton++;
    else if (name == "phot") c->nPhoto++;
    else if (name == "UserSpecialCut") { c->nCut++; c->cutEnergy += dep; return; }
    else { c->nOther++; return; }
    if (!ev->hit) { ev->hit = true; c->first[i]++; }
  }
};

struct Beam : G4VUserPrimaryGeneratorAction {
  G4ParticleGun gun{1};
  Beam() {
    gun.SetParticleDefinition(G4Gamma::Gamma());
    gun.SetParticleEnergy(kEnergy);
    gun.SetParticleMomentumDirection({0, 0, 1});
  }
  void GeneratePrimaries(G4Event* e) override {
    const double x = (G4UniformRand() - 0.5) * kBeam, y = (G4UniformRand() - 0.5) * kBeam;
    gun.SetParticlePosition({x, y, -kBox / 2 - kGap});
    gun.GeneratePrimaryVertex(e);
  }
};

struct RunAction : G4UserRunAction { G4Run* GenerateRun() override { return new Counts; } };

struct Actions : G4VUserActionInitialization {
  void BuildForMaster() const override { SetUserAction(new RunAction); }
  void Build() const override {
    SetUserAction(new Beam);
    SetUserAction(new RunAction);
    auto e = new EventAction;
    SetUserAction(e);
    SetUserAction(new SteppingAction(e));
  }
};

// the model that is really in use, for the log
std::string Model(const char* process) {
  auto p = dynamic_cast<G4VEmProcess*>(G4ProcessTable::GetProcessTable()->FindProcess(process, G4Gamma::Gamma()));
  return p && p->EmModel() ? p->EmModel()->GetName() : "none";
}

template <class A> void List(std::ofstream& f, const char* name, const A& a) {
  f << "  \"" << name << "\": [";
  for (size_t i = 0; i < a.size(); ++i) f << (i ? ", " : "") << a[i];
  f << "],\n";
}

int main(int argc, char** argv) {
  const std::string mode = argc > 1 ? argv[1] : "";
  if (!((mode == "run" && argc >= 5) || (mode == "tables" && argc == 3))) {
    G4cerr << "use: b1ref run <photons> <seed> <out.json> [threads]  or  b1ref tables <out.csv>" << G4endl;
    return 1;
  }
  const bool run = mode == "run";
  const int photons = run ? std::stoi(argv[2]) : 1;
  const long seed = run ? std::stol(argv[3]) : 1;
  const std::string out = run ? argv[4] : argv[2];
  const int threads = run ? (argc > 5 ? std::stoi(argv[5]) : 12) : 1;
  if (run && argc > 6) gCutoff = std::stod(argv[6]) * keV;

  auto rm = G4RunManagerFactory::CreateRunManager(run ? G4RunManagerType::MT : G4RunManagerType::Serial);
  if (run) rm->SetNumberOfThreads(threads);
  rm->SetVerboseLevel(0);
  rm->SetUserInitialization(new Detector);
  rm->SetUserInitialization(new Physics);
  rm->SetUserInitialization(new Actions);
  rm->Initialize();
  G4Random::setTheSeed(seed);
  const auto t0 = std::chrono::steady_clock::now();
  rm->BeamOn(photons);
  const double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();

  std::ofstream f(out);
  f << std::setprecision(12);
  if (!run) {
    // the tables Geant4 really uses while tracking, plus the point halfway to the next one
    G4EmCalculator calc;
    const int n = 256;
    const double lo = std::log(10.0), hi = std::log(512.0);
    f << "energy_keV,compton_per_cm,photoelectric_per_cm,is_grid_point\n";
    for (int i = 0; i <= 2 * (n - 1); ++i) {
      const double e = std::exp(lo + (hi - lo) * i / (2.0 * (n - 1)));
      f << e << "," << calc.GetCrossSectionPerVolume(e * keV, "gamma", "compt", "G4_WATER") * cm << ","
        << calc.GetCrossSectionPerVolume(e * keV, "gamma", "phot", "G4_WATER") * cm << "," << (i % 2 == 0) << "\n";
    }
  } else {
    auto c = static_cast<const Counts*>(rm->GetCurrentRun());
    auto table = G4ProductionCutsTable::GetProductionCutsTable();
    auto water = G4NistManager::Instance()->FindOrBuildMaterial("G4_WATER");
    double ecut = -1, sum = 0;  // the electron cut in water, as an energy
    for (size_t i = 0; i < table->GetTableSize(); ++i)
      if (table->GetMaterialCutsCouple(i)->GetMaterial() == water) ecut = (*table->GetEnergyCutsVector(1))[i];
    for (double x : c->e) sum += x;
    f << "{\n  \"geant4\": \"" << G4Version << "\",\n  \"em_data\": \"" << (std::getenv("G4LEDATA") ? std::getenv("G4LEDATA") : "") << "\",\n"
      << "  \"random_engine\": \"" << G4Random::getTheEngine()->name() << "\",\n"
      << "  \"compton_model\": \"" << Model("compt") << "\",\n  \"photoelectric_model\": \"" << Model("phot") << "\",\n"
      << "  \"photons\": " << c->GetNumberOfEvent() << ",\n  \"seed\": " << seed << ",\n  \"threads\": " << threads << ",\n  \"seconds\": " << sec << ",\n"
      << "  \"photon_energy_keV\": " << kEnergy / keV << ",\n  \"cutoff_keV\": " << gCutoff / keV << ",\n  \"water_g_cm3\": " << water->GetDensity() / (g / cm3) << ",\n"
      << "  \"electron_cut_in_water_MeV\": " << ecut / MeV << ",\n"
      << "  \"energy_in_keV\": " << kEnergy / keV * c->GetNumberOfEvent() << ",\n  \"absorbed_keV\": " << sum << ",\n  \"escaped_keV\": " << c->escaped << ",\n"
      << "  \"border_energy_keV\": " << c->borderEnergy << ",\n  \"cutoff_energy_keV\": " << c->cutEnergy << ",\n"
      << "  \"n_compton\": " << c->nCompton << ",\n  \"n_photoelectric\": " << c->nPhoto << ",\n  \"n_cutoff\": " << c->nCut << ",\n"
      << "  \"n_escaped\": " << c->nEscaped << ",\n  \"n_electron_steps\": " << c->nElectronSteps << ",\n  \"n_other\": " << c->nOther << ",\n";
    List(f, "slice_keV", c->e);
    List(f, "slice_keV2", c->e2);
    List(f, "first_hits", c->first);
    for (int k = 0; k < 3; ++k) { List(f, ("profile_x_" + std::to_string(kProfile[k]) + "cm").c_str(), c->px[k]); List(f, ("profile_y_" + std::to_string(kProfile[k]) + "cm").c_str(), c->py[k]); }
    f << "  \"slice_mass_g\": 900\n}\n";
  }
  f.close();
  G4cout << "saved " << out << " in " << sec << " s" << G4endl;
  delete rm;
}
